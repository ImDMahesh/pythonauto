#updated_pom.py
import xml.etree.ElementTree as ET
import sys
import re
import shutil
import os

# Helper function for pretty-print indentation
def indent(elem, level=0):
    i = "\n" + level*"    "
    if len(elem):
        if not elem.text or not elem.text.strip():
            elem.text = i + "    "
        for child in elem:
            indent(child, level+1)
        if not child.tail or not child.tail.strip():
            child.tail = i
    if level and (not elem.tail or not elem.tail.strip()):
        elem.tail = i

def update_pom(pom_file):
    # Register namespaces to avoid ns0 prefixes
    ET.register_namespace('', "http://maven.apache.org/POM/4.0.0")
    ET.register_namespace('xsi', "http://www.w3.org/2001/XMLSchema-instance")

    # Validate file name
    if os.path.basename(pom_file).lower() != "pom.xml" and not pom_file.lower().endswith(".xml"):
        print("Error: Only pom.xml or .xml files are supported as input.")
        sys.exit(1)

    # Parse XML safely
    try:
        tree = ET.parse(pom_file)
    except ET.ParseError:
        print("Error: File is not a valid XML.")
        sys.exit(1)

    root = tree.getroot()

    # Maven POM namespace
    ns = {'mvn': 'http://maven.apache.org/POM/4.0.0'}

    # Validate content: must contain <dependencies>/<dependency>
    dependencies = root.findall('.//mvn:dependencies/mvn:dependency', ns)
    if not dependencies:
        print("Error: File does not contain valid <dependencies>/<dependency> sections. Not a proper pom.xml.")
        sys.exit(1)

    # Create backup before modifying
    backup_file = pom_file + ".bak"
    if not os.path.exists(backup_file):
        shutil.copy2(pom_file, backup_file)
        print(f"Backup created: {backup_file}")
    else:
        print(f"Backup already exists: {backup_file}")

    # Find or create <properties> section
    properties = root.find('mvn:properties', ns)
    if properties is None:
        properties = ET.Element('properties')
        root.append(properties)

    # Iterate through dependencies
    for dep in dependencies:
        artifactId = dep.find('mvn:artifactId', ns)
        version = dep.find('mvn:version', ns)

        if artifactId is not None and version is not None and version.text:
            version_text = version.text.strip()
            artifact_name = artifactId.text.strip()
            property_key = f"{artifact_name}.version"

            # Skip if already in ${...} format
            if re.match(r'^\$\{.*\}$', version_text):
                continue

            # Replace version with ${artifact.version}
            version.text = f"${{{property_key}}}"

            # Add property if not already present
            existing = properties.find(property_key)
            if existing is None:
                new_prop = ET.Element(property_key)
                new_prop.text = version_text
                properties.append(new_prop)

    # Pretty-print indentation before saving
    indent(root)

    # Write back updated pom.xml
    tree.write(pom_file, encoding="utf-8", xml_declaration=True)
    print(f"Updated {pom_file} successfully.")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 update_pom.py pom.xml")
        sys.exit(1)

    pom_file = sys.argv[1]
    update_pom(pom_file)
