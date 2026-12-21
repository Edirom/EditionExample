#!/usr/bin/env python3
"""
Validate the XML files of an Edirom edition.

Every file is checked against the schemas it declares (<?xml-model?> for RELAX NG,
Schematron and XSD, xsi:schemaLocation and xsi:noNamespaceSchemaLocation). A declared
RELAX NG schema with embedded Schematron rules is also checked against these rules.
Declarations that can't be loaded or aren't supported are reported as errors, and an MEI
file whose declared schema version differs from its @meiversion is an error, too.

Files without a usable declaration are checked against the schema for their kind of data:

- MEI:  mei-all.rng of the version in @meiversion, incl. the embedded Schematron rules
- TEI:  tei_all.rng, incl. the embedded Schematron rules
- Edirom edition file: edirom_edition.xsd and edirom.sch from edirom-edition-schema
- prefs.xml: prefs.rng from edirom-edition-schema
- all other XML files (SVG, X3D, locale files, …): well-formedness only

Known errors can be allowed in known-errors.tsv (next to this script), so that
only new errors make the check fail. Schematron asserts with role="warning" are
reported as warnings and never make the check fail.

Requirements: Java 11+ and Python 3.8+. Tools and schemas are downloaded into a
cache directory outside the repository (default: ~/.cache/edirom-validation).

Usage: validate.py [--cache DIR] [--known-errors FILE] [REPO_DIR]
"""

import argparse
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent

MAVEN = "https://repo1.maven.org/maven2"
TOOLS = {
    "jing.jar": f"{MAVEN}/org/relaxng/jing/20220510/jing-20220510.jar",
    "saxon.jar": f"{MAVEN}/net/sf/saxon/Saxon-HE/12.5/Saxon-HE-12.5.jar",
    "xmlresolver.jar": f"{MAVEN}/org/xmlresolver/xmlresolver/5.2.2/xmlresolver-5.2.2.jar",
    "xmlresolver-data.jar": f"{MAVEN}/org/xmlresolver/xmlresolver/5.2.2/xmlresolver-5.2.2-data.jar",
    "schxslt.jar": f"{MAVEN}/name/dmaus/schxslt/schxslt/1.10.1/schxslt-1.10.1.jar",
}
MEI_RNG = "https://music-encoding.org/schema/{version}/mei-all.rng"
TEI_RNG = "https://www.tei-c.org/release/xml/tei/custom/schema/relaxng/tei_all.rng"
SCHEMA_REPO = "https://raw.githubusercontent.com/Edirom/edirom-edition-schema/develop"
EDITION_FILES = ["edirom_edition.xsd", "xlink.xsd", "xhtml1-strict.xsd", "xml.xsd", "edirom.sch"]

NS_MEI = "http://www.music-encoding.org/ns/mei"
NS_XSI = "http://www.w3.org/2001/XMLSchema-instance"
SCHEMA_TYPES = {
    "http://relaxng.org/ns/structure/1.0": "rng",
    "http://purl.oclc.org/dsdl/schematron": "sch",
    "http://www.w3.org/2001/XMLSchema": "xsd",
}
EXTENSION_TYPES = {".rng": "rng", ".rnc": "rnc", ".sch": "sch", ".xsd": "xsd"}
NS_TEI = "http://www.tei-c.org/ns/1.0"
NS_EDIROM = "http://www.edirom.de/ns/1.3"
EXTENSIONS = {".xml", ".svg", ".x3d", ".xconf"}
SKIP_DIRS = {".git", "build", "dist", "node_modules"}


# ---------------------------------------------------------------- downloads

USER_AGENT = "edirom-validation (+https://github.com/Edirom/EditionExample)"


class DownloadError(Exception):
    pass


def download(url, target, attempts=5, fatal=True):
    """Download a file once; retries with a growing pause if the server is busy (e.g. HTTP 429).

    Without `fatal`, a failed download raises DownloadError instead of ending the script.
    """
    if target.exists():
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                target.write_bytes(response.read())
            return target
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ValueError) as error:
            code = getattr(error, "code", None)
            retry = code is None or code == 429 or code >= 500
            if not retry or attempt == attempts:
                if fatal:
                    sys.exit(f"Could not download {url}: {error}")
                raise DownloadError(str(error))
            retry_after = getattr(error, "headers", None) and error.headers.get("Retry-After")
            pause = int(retry_after) if retry_after and retry_after.isdigit() else 5 * 2 ** (attempt - 1)
            print(f"Download of {url} failed ({error}), retrying in {min(pause, 120)} s …", flush=True)
            time.sleep(min(pause, 120))


def slug(url):
    return re.sub(r"[^A-Za-z0-9.]+", "_", url.split("://", 1)[-1])


class Cache:
    def __init__(self, path):
        self.path = Path(path)
        self.tools = {name: download(url, self.path / "tools" / name) for name, url in TOOLS.items()}
        unzip(self.tools["schxslt.jar"], self.path / "tools" / "schxslt")
        self.schxslt = self.path / "tools" / "schxslt" / "xslt" / "2.0" / "pipeline-for-svrl.xsl"

    def schema(self, url, fatal=True):
        return download(url, self.path / "schemas" / slug(url), fatal=fatal)

    def edition_schema(self, base=f"{SCHEMA_REPO}/edirom-edition/v1.3.0", fatal=True):
        """The edition schema with the files it imports, from a folder of edirom-edition-schema."""
        folder = self.path / "schemas" / slug(base)
        for name in EDITION_FILES:
            download(f"{base}/{name}", folder / name, fatal=fatal)
        # use the local copy of xml.xsd instead of fetching it from w3.org
        xsd = folder / "edirom_edition.xsd"
        text = xsd.read_text(encoding="utf-8")
        xsd.write_text(text.replace('schemaLocation="http://www.w3.org/2001/xml.xsd"',
                                    'schemaLocation="xml.xsd"'), encoding="utf-8")
        return folder

    def prefs_schema(self):
        return download(f"{SCHEMA_REPO}/prefs/v1.0/prefs.rng",
                        self.path / "schemas" / "prefs-v1.0" / "prefs.rng")


def unzip(jar, target):
    if not target.exists():
        import zipfile
        with zipfile.ZipFile(jar) as archive:
            archive.extractall(target)


# ---------------------------------------------------------------- validators

class Finding:
    def __init__(self, path, message, line=None, level="error", where=None):
        self.path, self.message, self.line, self.level, self.where = path, message, line, level, where

    def key(self):
        return re.sub(r"\s+", " ", self.message).strip()


def run_java(args):
    # English messages everywhere, so that known-errors.tsv matches on every computer
    result = subprocess.run(["java", "-Duser.language=en", "-Duser.country=US", *args],
                            capture_output=True, text=True)
    return result.stdout + result.stderr


def jing(cache, rng, path, rel, compact=False):
    findings = []
    options = ["-c"] if compact else []
    for line in run_java(["-jar", str(cache.tools["jing.jar"]), *options, str(rng), str(path)]).splitlines():
        match = re.match(r"^.*?:(\d+):\d+: (error|fatal|warning): (.*)$", line)
        if match:
            level = "warning" if match.group(2) == "warning" else "error"
            findings.append(Finding(rel, match.group(3), int(match.group(1)), level))
        elif line.strip() and "SVE" not in line and not line.startswith("OpenJDK"):
            findings.append(Finding(rel, line.strip()))
    return findings


def xsd(cache, schema, path, rel):
    """`schema` is a local file or a URL (then the schemas it imports are resolved from there)."""
    findings = []
    # some schemas (e.g. X3D) and their DTDs use more entities than Java allows by default
    output = run_java(["-Djdk.xml.entityExpansionLimit=0", "-Djdk.xml.totalEntitySizeLimit=0",
                       str(HERE / "XsdValidate.java"), str(schema), str(path)])
    for line in output.splitlines():
        parts = line.split("\t", 2)
        if len(parts) == 3 and parts[0] in ("ERROR", "FATAL"):
            findings.append(Finding(rel, parts[2], int(parts[1]) if parts[1].isdigit() else None))
        elif line.strip() and "SVE" not in line and not line.startswith("OpenJDK"):
            findings.append(Finding(rel, line.strip()))
    return findings


def saxon(cache, source, stylesheet, output):
    classpath = os.pathsep.join(str(cache.tools[name])
                                for name in ("saxon.jar", "xmlresolver.jar", "xmlresolver-data.jar"))
    return run_java(["-cp", classpath, "net.sf.saxon.Transform",
                     f"-s:{source}", f"-xsl:{stylesheet}", f"-o:{output}"])


def compiled_schematron(cache, schema, from_rng):
    """Compile a Schematron file (or the Schematron embedded in an RNG schema) once."""
    name = slug(str(schema.relative_to(cache.path)) if cache.path in schema.parents else str(schema))
    target = cache.path / "compiled" / (name + ".xsl")
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        sch = schema
        if from_rng:
            sch = cache.path / "compiled" / (name + ".sch")
            saxon(cache, schema, HERE / "extract-schematron.xsl", sch)
        saxon(cache, sch, cache.schxslt, target)
    return target


def schematron(cache, schema, from_rng, path, rel):
    stylesheet = compiled_schematron(cache, schema, from_rng)
    report = cache.path / "reports" / (slug(rel) + ".svrl")
    report.parent.mkdir(parents=True, exist_ok=True)
    if report.exists():
        report.unlink()
    output = saxon(cache, path, stylesheet, report)
    if not report.exists():
        return [Finding(rel, "Schematron could not be run: " + output.strip()[:300])]
    findings = []
    svrl = "{http://purl.oclc.org/dsdl/svrl}"
    for element in ET.parse(report).getroot().iter():
        if element.tag in (svrl + "failed-assert", svrl + "successful-report"):
            text = element.find(svrl + "text")
            message = re.sub(r"\s+", " ", "".join(text.itertext()) if text is not None else "").strip()
            level = "warning" if element.get("role") in ("warning", "warn", "info", "information") else "error"
            where = re.sub(r"Q\{[^}]*\}", "", element.get("location", ""))
            findings.append(Finding(rel, message, None, level, where))
    return findings


def has_embedded_schematron(rng):
    return "http://purl.oclc.org/dsdl/schematron" in rng.read_text(encoding="utf-8", errors="replace")


def declarations(path, root):
    """The schemas a file declares: a list of (type, href, origin)."""
    text = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8", errors="replace"), flags=re.S)
    prolog = text[:re.search(r"<(?![?!])", text).start()]
    found = []
    for pi in re.findall(r"<\?xml-model\s(.*?)\?>", prolog, re.S):
        attributes = dict((m[0], m[1] or m[2]) for m in re.findall(r'(\w+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', pi))
        href = attributes.get("href", "")
        kind = SCHEMA_TYPES.get(attributes.get("schematypens", "")) \
            or EXTENSION_TYPES.get(os.path.splitext(href.split("#")[0])[1].lower(), "unsupported")
        if attributes.get("schematypens") and attributes["schematypens"] not in SCHEMA_TYPES:
            kind = "unsupported"
        found.append((kind, href, "xml-model"))
    locations = root.get(f"{{{NS_XSI}}}schemaLocation", "").split()
    namespace = root.tag[1:].split("}")[0] if root.tag.startswith("{") else ""
    pairs = dict(zip(locations[::2], locations[1::2]))
    if namespace in pairs:
        found.append(("xsd", pairs[namespace], "xsi:schemaLocation"))
    if root.get(f"{{{NS_XSI}}}noNamespaceSchemaLocation"):
        found.append(("xsd", root.get(f"{{{NS_XSI}}}noNamespaceSchemaLocation"), "xsi:noNamespaceSchemaLocation"))
    return found


def load_declared(cache, kind, href, path):
    """A declared schema as a local file, or a URL for XSD. Raises DownloadError if it can't be loaded."""
    if re.match(r"^https?://", href):
        if kind == "xsd":
            match = re.match(r"^(https://raw\.githubusercontent\.com/Edirom/edirom-edition-schema/.*)/edirom_edition\.xsd$", href)
            if match:
                return cache.edition_schema(match.group(1), fatal=False) / "edirom_edition.xsd"
            download(href, cache.path / "schemas" / slug(href), fatal=False)  # checks that it exists
            return href
        return cache.schema(href, fatal=False)
    local = Path(urllib.request.url2pathname(href[5:])) if href.startswith("file:") else path.parent / href
    if not href or not local.is_file():
        raise DownloadError("file not found")
    return local


def declared_mei_versions(found):
    return {m.group(1) for _, href, _ in found
            for m in [re.search(r"music-encoding\.org/schema/([^/]+)/", href)] if m}


def builtin(cache, root, path, rel):
    """Validation by kind of data, for files without a usable declaration."""
    if root.tag == f"{{{NS_MEI}}}mei":
        version = root.get("meiversion")
        if not version:
            return "MEI", [Finding(rel, "missing @meiversion on the root element")]
        rng = cache.schema(MEI_RNG.format(version=version))
        return f"MEI {version}", jing(cache, rng, path, rel) + schematron(cache, rng, True, path, rel)

    if root.tag == f"{{{NS_TEI}}}TEI":
        rng = cache.schema(TEI_RNG)
        return "TEI", jing(cache, rng, path, rel) + schematron(cache, rng, True, path, rel)

    if root.tag == f"{{{NS_EDIROM}}}edition":
        folder = cache.edition_schema()
        return ("Edirom edition 1.3.0", xsd(cache, folder / "edirom_edition.xsd", path, rel)
                + schematron(cache, folder / "edirom.sch", False, path, rel))

    if root.tag == "prefs":
        return "Edirom prefs 1.0", jing(cache, cache.prefs_schema(), path, rel)

    return None, []


def label(root):
    if root.tag == f"{{{NS_MEI}}}mei":
        return f"MEI {root.get('meiversion', '')}".strip()
    return {f"{{{NS_TEI}}}TEI": "TEI", f"{{{NS_EDIROM}}}edition": "Edirom edition",
            "prefs": "Edirom prefs"}.get(root.tag, root.tag.split("}")[-1])


def validate_file(cache, path, rel):
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as error:
        return "well-formedness", [Finding(rel, f"not well-formed: {error}", error.position[0])]

    findings, applied, schematron_done, rngs = [], 0, set(), []
    found = declarations(path, root)
    for kind, href, origin in found:
        if kind == "unsupported":
            findings.append(Finding(rel, f"unsupported schema declaration in {origin}: {href}"))
            continue
        try:
            schema = load_declared(cache, kind, href, path)
        except DownloadError as error:
            findings.append(Finding(rel, f"declared schema could not be loaded ({origin}): {href} ({error})"))
            continue
        applied += 1
        if kind in ("rng", "rnc"):
            findings += jing(cache, schema, path, rel, compact=(kind == "rnc"))
            if kind == "rng":
                rngs.append(schema)
        elif kind == "xsd":
            findings += xsd(cache, schema, path, rel)
        elif kind == "sch" and schema not in schematron_done:
            # Schematron declared with a RELAX NG schema means the rules embedded in it
            from_rng = schema.suffix == ".rng"
            if not from_rng or has_embedded_schematron(schema):
                findings += schematron(cache, schema, from_rng, path, rel)
            schematron_done.add(schema)
    # the Schematron rules embedded in a declared RELAX NG schema always apply
    for rng in rngs:
        if rng not in schematron_done and has_embedded_schematron(rng):
            findings += schematron(cache, rng, True, path, rel)
            schematron_done.add(rng)

    if root.tag == f"{{{NS_MEI}}}mei" and root.get("meiversion"):
        for version in sorted(declared_mei_versions(found) - {root.get("meiversion")}):
            findings.append(Finding(rel, f"the declared MEI schema is version {version}, "
                                         f"but @meiversion is {root.get('meiversion')}"))

    if applied:
        return f"{label(root)} (declared)", findings

    # no usable declaration: validate by kind of data (and keep the errors about broken declarations)
    kind, more = builtin(cache, root, path, rel)
    if kind is None:
        return "well-formedness", findings
    return f"{kind} (built-in)", findings + more


# ---------------------------------------------------------------- known errors

def load_known_errors(path):
    """Lines: <file> TAB <regular expression for the message> TAB <maximum count>"""
    allowed = []
    if path.exists():
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 3:
                sys.exit(f"{path.name}, line {number}: expected <file> TAB <message regex> TAB <count>")
            allowed.append({"file": parts[0].strip(), "pattern": re.compile(parts[1].strip()),
                            "count": int(parts[2]), "used": 0, "line": number})
    return allowed


def is_allowed(finding, allowed):
    for entry in allowed:
        if entry["file"] == finding.path and entry["used"] < entry["count"] \
                and entry["pattern"].search(finding.key()):
            entry["used"] += 1
            return True
    return False


# ---------------------------------------------------------------- reporting

def escape(text):
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("repo", nargs="?", default=".")
    parser.add_argument("--cache", default=os.environ.get("EDIROM_VALIDATION_CACHE",
                                                          str(Path.home() / ".cache" / "edirom-validation")))
    parser.add_argument("--known-errors", default=str(HERE / "known-errors.tsv"))
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    cache = Cache(args.cache)
    allowed = load_known_errors(Path(args.known_errors))
    github = os.environ.get("GITHUB_ACTIONS") == "true"

    files = sorted(p for p in repo.rglob("*")
                   if p.is_file() and p.suffix in EXTENSIONS
                   and not any(part in SKIP_DIRS for part in p.relative_to(repo).parts))

    rows, new_errors = [], 0
    for path in files:
        rel = path.relative_to(repo).as_posix()
        kind, findings = validate_file(cache, path, rel)
        errors = [f for f in findings if f.level == "error"]
        warnings = [f for f in findings if f.level == "warning"]
        unexpected = [f for f in errors if not is_allowed(f, allowed)]
        new_errors += len(unexpected)
        for finding in unexpected:
            where = f" ({finding.where})" if finding.where else ""
            print(f"ERROR   {rel}:{finding.line or ''} {finding.message}{where}")
            if github:
                line = f",line={finding.line}" if finding.line else ""
                print(f"::error file={rel}{line}::{escape(finding.message + where)}")
        # Warnings are only counted in the summary table: in Edirom data they are mostly
        # cross-file references in @plist, which MEI's Schematron can't resolve.
        rows.append((rel, kind, len(unexpected), len(errors) - len(unexpected), len(warnings)))

    print()
    print(f"{'file':78} {'checked as':28} new  known  warnings")
    for rel, kind, new, known, warns in rows:
        print(f"{rel:78} {kind:28} {new:3}  {known:5}  {warns:8}")

    unused = [e for e in allowed if e["used"] < e["count"]]
    for entry in unused:
        note = (f"known error no longer found ({entry['used']} of {entry['count']}), please update "
                f"known-errors.tsv line {entry['line']}: {entry['file']}")
        print("NOTICE  " + note)
        if github:
            print(f"::notice file=.github/validation/known-errors.tsv,line={entry['line']}::{escape(note)}")

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as out:
            out.write("## XML validation\n\n| file | checked as | new errors | known errors | warnings |\n"
                      "|---|---|---|---|---|\n")
            for rel, kind, new, known, warns in rows:
                out.write(f"| `{rel}` | {kind} | {'**' + str(new) + '**' if new else 0} | {known} | {warns} |\n")
            if unused:
                out.write("\nKnown errors that no longer occur – please remove them from "
                          "`.github/validation/known-errors.tsv`:\n\n")
                for entry in unused:
                    out.write(f"- line {entry['line']}: `{entry['file']}`\n")

    print()
    print(f"{new_errors} new error(s) in {len(files)} files.")
    return 1 if new_errors else 0


if __name__ == "__main__":
    sys.exit(main())
