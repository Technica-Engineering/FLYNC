import abc
import click
import typing
import logging
import pydantic


class BaseGenerator(pydantic.BaseModel, metaclass=abc.ABCMeta):
    """Base class for all generators allowing for later extension"""

    type: typing.ClassVar[typing.Literal["base"]] = "base"
    _logger: logging.Logger = pydantic.PrivateAttr(default=None)

    def model_post_init(self, __context):
        self._logger = (
            logging.getLogger("flync")
            .getChild("flync-4-someip")
            .getChild(self.__class__.__name__)
        )
        return super().model_post_init(__context)

    @property
    def logger(self) -> logging.Logger:
        """access the logger"""
        return self._logger

    @classmethod
    def register_cli_command(cls, cli: click.Group) -> None:
        """allows the generator to register itself as a subcommand to the
        command line
        """

        @cli.command(cls.type)
        @click.pass_context
        def __command__(ctx):
            """a dummy generator that won't do stuff"""
            click.echo("TEST")
            click.echo(f"{ctx}")

    @abc.abstractmethod
    def generate(self, *args, **kwargs):
        """the main function to generate"""
        raise NotImplementedError()


class DummyGenerator(BaseGenerator):
    def generate(self, *args, **kwargs):
        return None
