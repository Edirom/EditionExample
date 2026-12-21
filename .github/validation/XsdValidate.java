import java.io.File;
import javax.xml.XMLConstants;
import javax.xml.transform.stream.StreamSource;
import javax.xml.validation.Schema;
import javax.xml.validation.SchemaFactory;
import javax.xml.validation.Validator;
import org.xml.sax.ErrorHandler;
import org.xml.sax.SAXParseException;

/**
 * Validates an XML file against an XSD with the Xerces implementation of the JDK
 * (the same as oXygen uses) and prints every error as LEVEL TAB LINE TAB MESSAGE.
 *
 * Usage: java XsdValidate.java SCHEMA.xsd|URL FILE.xml
 */
public class XsdValidate {
    public static void main(String[] args) throws Exception {
        // a URL is read from there, so that the schemas it imports are found relative to it
        StreamSource source = args[0].matches("^https?://.*") ? new StreamSource(args[0]) : new StreamSource(new File(args[0]));
        Schema schema = SchemaFactory.newInstance(XMLConstants.W3C_XML_SCHEMA_NS_URI).newSchema(source);
        Validator validator = schema.newValidator();
        validator.setErrorHandler(new ErrorHandler() {
            void print(String level, SAXParseException e) {
                System.out.println(level + "\t" + e.getLineNumber() + "\t" + e.getMessage());
            }
            public void warning(SAXParseException e) { print("WARNING", e); }
            public void error(SAXParseException e) { print("ERROR", e); }
            public void fatalError(SAXParseException e) { print("FATAL", e); }
        });
        try {
            validator.validate(new StreamSource(new File(args[1])));
        } catch (SAXParseException e) {
            // already reported by the error handler
        }
    }
}
