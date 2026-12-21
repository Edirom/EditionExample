<?xml version="1.0" encoding="UTF-8"?>
<!--
    Collects the Schematron rules embedded in a RelaxNG schema (e.g. mei-all.rng, tei_all.rng)
    into a standalone Schematron file. Rules outside a sch:pattern get a pattern of their own,
    so that each of them is checked (in a pattern, only the first matching rule fires).
-->
<xsl:stylesheet version="2.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
    xmlns:sch="http://purl.oclc.org/dsdl/schematron">
    <xsl:template match="/">
        <sch:schema queryBinding="xslt2">
            <xsl:for-each-group select="//sch:ns" group-by="@prefix">
                <sch:ns prefix="{@prefix}" uri="{@uri}"/>
            </xsl:for-each-group>
            <xsl:copy-of select="//sch:let[not(ancestor::sch:rule)]"/>
            <xsl:copy-of select="//sch:pattern"/>
            <xsl:for-each select="//sch:rule[not(ancestor::sch:pattern)]">
                <sch:pattern>
                    <xsl:copy-of select="."/>
                </sch:pattern>
            </xsl:for-each>
        </sch:schema>
    </xsl:template>
</xsl:stylesheet>
