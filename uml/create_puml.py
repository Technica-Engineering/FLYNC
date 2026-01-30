from dataclasses import dataclass
from importlib import import_module
from inspect import isabstract
from re import compile as re_compile
from typing import Dict, List, Type
from typing import Type, Dict, List
from py2puml.inspection import inspectclass
from py2puml.domain.umlclass import UmlAttribute, UmlClass
from py2puml.domain.umlitem import UmlItem
from py2puml.domain.umlrelation import RelType, UmlRelation
from py2puml.parsing.astvisitors import shorten_compound_type_annotation
from py2puml.parsing.moduleresolver import ModuleResolver
from py2puml.parsing.parseclassconstructor import parse_class_constructor
from py2puml.parsing import compoundtypesplitter
from flync.model.flync_4_ecu import ECU


def inspect_static_attributes(
    class_type: Type,
    class_type_fqn: str,
    root_module_name: str,
    domain_items_by_fqn,
    domain_relations,
):
    """
    Adds the definitions:
    - of the inspected type
    - of its static attributes from the class annotations (type and relation)
    """
    # defines the class being inspected
    definition_attrs = []
    uml_class = UmlClass(
        name=class_type.__name__,
        fqn=class_type_fqn,
        attributes=definition_attrs,
        is_abstract=isabstract(class_type),
    )
    domain_items_by_fqn[class_type_fqn] = uml_class
    # investigate_domain_definition(class_type)

    type_annotations = getattr(class_type, "__annotations__", None)
    if type_annotations is not None:
        # stores only once the compositions towards the same class
        relations_by_target_fqdn: Dict[str:UmlRelation] = {}
        # utility which outputs the fully-qualified name of the attribute types
        module_resolver = ModuleResolver(import_module(class_type.__module__))

        # builds the definitions of the class attrbutes and their relationships by iterating over the type annotations
        for attr_name, attr_class in type_annotations.items():
            attr_raw_type = str(attr_class)
            concrete_type_match = inspectclass.CONCRETE_TYPE_PATTERN.search(
                attr_raw_type
            )
            # basic type
            if concrete_type_match:
                concrete_type = concrete_type_match.group(1)
                # appends a composition relationship if the attribute is a class from the inspected domain
                if attr_class.__module__.startswith(root_module_name):
                    attr_type = attr_class.__name__
                    attr_fqn = f"{attr_class.__module__}.{attr_class.__name__}"
                    relations_by_target_fqdn[attr_fqn] = UmlRelation(
                        uml_class.fqn, attr_fqn, RelType.COMPOSITION
                    )
                else:
                    attr_type = concrete_type
            # compound type (tuples, lists, dictionaries, etc.)
            elif "typing.Literal" in attr_raw_type:
                continue
            else:
                attr_type, full_namespaced_definitions = (
                    shorten_compound_type_annotation(
                        attr_raw_type, module_resolver
                    )
                )
                relations_by_target_fqdn.update(
                    {
                        attr_fqn: UmlRelation(
                            uml_class.fqn, attr_fqn, RelType.COMPOSITION
                        )
                        for attr_fqn in full_namespaced_definitions
                        if attr_fqn.startswith(root_module_name)
                    }
                )

            uml_attr = UmlAttribute(attr_name, attr_type, static=True)
            definition_attrs.append(uml_attr)

        domain_relations.extend(relations_by_target_fqdn.values())

    return definition_attrs


inspectclass.inspect_static_attributes = inspect_static_attributes


def remove_forward_references(fr, mod):
    if "ECU" in fr:
        return ECU.__module__ + ".ECU"


# compoundtypesplitter.remove_forward_references = remove_forward_references


def create_puml_main():
    print("creating puml")
    try:
        with open("docs/flync.puml", "w", encoding="utf8") as puml_file:
            puml_file.writelines(py2puml("src/flync", "flync"))
    except Exception as e:
        print(e)
        raise


from py2puml.py2puml import py2puml

if __name__ == "__main__":
    create_puml_main()
