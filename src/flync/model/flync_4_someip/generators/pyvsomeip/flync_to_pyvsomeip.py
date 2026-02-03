"""a generator that converts flync to pyvsomeip code"""

import logging
import os
import re
import shutil
import typing

import click
import jinja2
import pydantic
import pydantic_yaml

from flync.model.flync_4_someip import (
    ServiceInterface,
    SOMEIPServiceConsumerDeployment,
    SOMEIPServiceDeployment,
    SOMEIPServiceProviderDeployment,
    UDPDeployment,
)
from flync.model.flync_4_someip.generators.base_generator import BaseGenerator

base_path = os.path.dirname(os.path.abspath(__file__))

environment = jinja2.Environment(loader=jinja2.FileSystemLoader(base_path))
template = environment.get_template("service.py.j2")
vsomeip_json_template = environment.get_template("vsomeip.config.json.j2")
dockerfile_template = environment.get_template("Dockerfile.j2")
docker_entrypoint_template = environment.get_template("entrypoint.sh.j2")
requirements_txt_template = environment.get_template("requirements.txt.j2")
main_py_template = environment.get_template("main.py.j2")
consumer_template = environment.get_template("consumer.py.j2")
consumer_main_py_template = environment.get_template("consumer.main.py.j2")


def camel_case_to_snake_case(name: str) -> str:
    """converts CamelCase to snake_case"""
    name = re.sub("(.)([A-Z][a-z]+)", r"\1_\2", name)
    return (
        re.sub("([a-z0-9])([A-Z])", r"\1_\2", name)
        .lower()
        .replace(" ", "")
        .replace("(", "")
        .replace(")", "")
    )


class FLYNCToPyVSOMEIPGenerator(BaseGenerator):
    """
    converts flync documents to pyvsomeip based stubs
    """

    type: typing.ClassVar[typing.Literal["pyvsomeip"]] = "pyvsomeip"

    @classmethod
    def register_cli_command(cls, cli: click.Group) -> None:
        """allows the generator to register itself as a subcommand to the
        command line"""

        @cli.command(cls.type)
        @click.argument(
            "FLYNC_FILES",
            type=click.Path(file_okay=True, dir_okay=True, exists=False),
            nargs=-1,
        )
        @click.option(
            "-d",
            "--dest-path",
            type=click.Path(file_okay=False, dir_okay=True, exists=False),
            required=True,
        )
        @click.pass_context
        def __command__(ctx, flync_files: typing.Tuple[str], dest_path: str):
            """
            converts a list of flync configuration objects
            to python-code-stubs which are using pyvsomeip
            """
            click.echo("flync-4-someip pyvsomeip-generator")
            logger = (
                logging.getLogger("flync")
                .getChild("flync-4-someip")
                .getChild("cli")
            )
            logger.info(f"flync files {flync_files}")
            deployments: typing.Dict[
                typing.Type[SOMEIPServiceConsumerDeployment]
                | typing.Type[
                    SOMEIPServiceProviderDeployment
                ] : typing.List[  # noqa: E203, E501
                    SOMEIPServiceConsumerDeployment
                ]
                | typing.List[SOMEIPServiceProviderDeployment]
            ] = {
                SOMEIPServiceConsumerDeployment: [],
                SOMEIPServiceProviderDeployment: [],
            }
            for flync_file in flync_files:
                try:
                    logger.info(
                        f"converting flync-file {flync_file} into {dest_path}"
                    )
                    instance: FLYNCToPyVSOMEIPGenerator = cls()
                    deployment: SOMEIPServiceDeployment = (
                        pydantic_yaml.parse_yaml_file_as(
                            typing.Annotated[
                                SOMEIPServiceConsumerDeployment
                                | SOMEIPServiceProviderDeployment,
                                pydantic.Field(discriminator="type"),
                            ],
                            flync_file,
                        )
                    )
                    deployments.setdefault(type(deployment), []).append(
                        deployment
                    )
                    logger.debug(
                        f"parsed deployment {deployment} ({type(deployment)}) "
                        f"from file {flync_file}"
                    )
                except Exception as e:
                    logger.exception(e)
                    exit(1)
            instance.generate(
                deployments[SOMEIPServiceConsumerDeployment]
                + deployments[SOMEIPServiceProviderDeployment],
                dest_path,
            )
            click.echo(f"generated results were stored into {dest_path}")

    def generate(
        self, deployments: typing.List[SOMEIPServiceDeployment], dest_path: str
    ):
        """
        converts a list of flync configuration objects
        to python-code-stubs which are using pyvsomeip
        """
        self.logger.debug(f"removing dest_path {dest_path}...")
        shutil.rmtree(dest_path, ignore_errors=True)
        self.logger.debug(f"dest_path {dest_path} removed")
        self.logger.debug(f"creating dest folder {dest_path}...")
        os.makedirs(dest_path, exist_ok=True)
        self.logger.debug(f"{dest_path} created successfully")
        self.logger.debug(f"{[type(d) for d in deployments]}")
        consumer_main_py_kwargs = {
            "service_classes": [],
            "camel_case_to_snake_case": camel_case_to_snake_case,
        }
        for depl in [
            d
            for d in deployments
            if type(d) is SOMEIPServiceConsumerDeployment
        ]:
            self.logger.debug(f"Deployment-Type: {depl.deployment_type}")
            self.logger.debug(
                f"creating service-interface-definition for "
                f"{depl.service.name}[0x{depl.service.id:02x}:"
                f"{depl.service.major_version}]"
            )
            service = depl.service
            snake_case_name = camel_case_to_snake_case(service.name)
            eventgroups = []
            service_class_name = (
                service.name.replace(" ", "")
                .replace("(", "_")
                .replace(")", "")
            )
            rendered = consumer_template.render(
                deployment=depl,
                service=service,
                service_class_name=service_class_name,
                eventgroups=eventgroups,
                provided_events=[],
                provided_events_by_eventgroup={},
                len=len,
                hex=hex,
                format=format,
                isinstance=isinstance,
                type=type,
                camel_case_to_snake_case=camel_case_to_snake_case,
            )
            try:
                os.unlink(
                    os.path.join(
                        base_path, f"{snake_case_name.replace(' ', '_')}.py"
                    )
                )
            except Exception:
                pass  # we don't care since the folder might not have existed

            py_filename = re.sub(
                r"_+",
                "_",
                f"{snake_case_name.replace(' ', '_').replace('(', '_').replace(')', '_')}"  # noqa E501
                f"_consumer.py",
            )
            with open(os.path.join(dest_path, py_filename), "w") as f:
                f.write("# TODO\n")
                f.write(rendered)
            self.logger.debug(
                f"template successfully rendered into "
                f"{os.path.join(dest_path, py_filename)}"
            )

            consumer_main_py_kwargs["service_classes"].append(
                (
                    os.path.splitext(py_filename)[0],
                    service_class_name + "_Consumer",
                    service,
                )
            )
        with open(os.path.join(dest_path, "consumer.py"), "w") as consumer_py:
            consumer_py.write(
                consumer_main_py_template.render(**consumer_main_py_kwargs)
            )

        for depl in [
            d
            for d in deployments
            if type(d) is SOMEIPServiceProviderDeployment
        ]:
            self.logger.debug(f"Deployment-Type: {depl.deployment_type}")
            self.logger.debug(
                f"creating service-interface-definition for "
                f"{depl.service.name}[0x{depl.service.id:02x}:"
                f"{depl.service.major_version}]"
            )
            service = depl.service
            snake_case_name = camel_case_to_snake_case(service.name)
            eventgroups = []
            rendered = template.render(
                deployment=depl,
                service=service,
                service_class_name=service.name.replace(" ", "")
                .replace("(", "_")
                .replace(")", ""),
                eventgroups=eventgroups,
                provided_events=[],
                provided_events_by_eventgroup={},
                len=len,
                hex=hex,
                format=format,
                isinstance=isinstance,
                type=type,
                camel_case_to_snake_case=camel_case_to_snake_case,
            )
            try:
                os.unlink(
                    os.path.join(
                        base_path, f"{snake_case_name.replace(' ', '_')}.py"
                    )
                )
            except Exception:
                pass  # we don't care since the folder might not have existed
            py_filename = re.sub(
                r"_+",
                "_",
                f"{snake_case_name.replace(' ', '_').replace('(', '_').replace(')', '_')}.py",  # noqa E501
            )
            with open(os.path.join(dest_path, py_filename), "w") as f:
                f.write("# TODO\n")
                f.write(rendered)
            self.logger.debug(
                f"template successfully rendered into "
                f"{os.path.join(dest_path, py_filename)}"
            )
            vsomeip_json = vsomeip_json_template.render(
                deployments=deployments,
                service=service,
                service_class_name=service.name.replace(" ", "")
                .replace("(", "_")
                .replace(")", ""),
                eventgroups=eventgroups,
                provided_events=[],
                provided_events_by_eventgroup={},
                len=len,
                hex=hex,
                format=format,
                isinstance=isinstance,
                type=type,
                camel_case_to_snake_case=camel_case_to_snake_case,
            )
            with open(
                os.path.join(dest_path, "vsomeip.server-config.json"), "w"
            ) as f:
                f.write(vsomeip_json)

            docker_entrypoint = docker_entrypoint_template.render(
                deployments=deployments, py_filename=py_filename
            )
            with open(os.path.join(dest_path, "entrypoint.sh"), "w") as f:
                f.write(docker_entrypoint)

            dockerfile = dockerfile_template.render()
            with open(os.path.join(dest_path, "Dockerfile"), "w") as f:
                f.write(dockerfile)

            requirements_txt = requirements_txt_template.render()
            with open(os.path.join(dest_path, "requirements.txt"), "w") as f:
                f.write(requirements_txt)
            self.logger.info("DONE")

            main_py = main_py_template.render(
                service_class_name=service.name.replace(" ", "")
                .replace("(", "_")
                .replace(")", ""),
                py_module=os.path.splitext(py_filename)[0],
                instance_id=1,
            )
            with open(os.path.join(dest_path, "main.py"), "w") as f:
                f.write(main_py)
            self.logger.info("DONE")


if __name__ == "__main__":
    ets_yaml = "./flync-4-someip/examples/enhanced_testability/ets.flync.yml"
    s = pydantic_yaml.parse_yaml_file_as(ServiceInterface, ets_yaml)

    depl = SOMEIPServiceDeployment(
        service=s,
        instance_id=1,
        endpoints=[UDPDeployment(port=35401, ip_address="160.48.199.101")],
    )
    flync_to_pyvsomeip = FLYNCToPyVSOMEIPGenerator()
    flync_to_pyvsomeip.generate(
        services=[s], deployments=[depl], dest_path="./generated"
    )
