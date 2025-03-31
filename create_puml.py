from py2puml.py2puml import py2puml

if __name__ == '__main__':
    # writes the PlantUML content in a file
    with open('docs/flync.puml', 'w', encoding='utf8') as puml_file:
        puml_file.writelines(py2puml('src/flync', 'flync'))