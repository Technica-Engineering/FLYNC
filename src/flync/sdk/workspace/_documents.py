"""Document opening and content merging for the FLYNC workspace loader."""

import logging
from pathlib import Path
from typing import Optional

from flync.core.annotations import Implied, ImpliedStrategy, OutputStrategy
from flync.model.flync_4_variability.resolution import ABSENT
from flync.sdk.utils.sdk_types import PathType

from ._variants import _WorkspaceVariants
from .document import Document, read_file

logger = logging.getLogger(__name__)


class _WorkspaceDocuments(_WorkspaceVariants):
    """Opens workspace documents and merges their content into model load-info dicts."""

    def _open_documents(self):
        """
        Open and parse every document in the workspace matching the configured file extension.

        Documents are read and parsed in this process, in sorted path order.

        Returns:
            None
        """
        if self.workspace_root is None:
            return
        for path in sorted(self.workspace_root.rglob(f"*{self.configuration.flync_file_extension}")):
            if path.is_file():
                self._open_document(path)

    def _open_document(self, uri: PathType):
        """
        Open a document, parse it, and add it to the workspace.

        Args:
            uri (str): The document's URI.

            text (str): The raw text content of the document.

        Returns: None
        """
        text = read_file(uri)
        uri = Document.normalize_uri(uri, self.workspace_root)
        doc = Document(uri, text, self.configuration.map_objects)
        doc.parse()
        self.documents[uri] = doc

    def _handle_implied_field_load(
        self,
        path: Path,
        module_load_info: dict,
        field_name: str,
        implied: Implied,
    ):
        """Fill ``field_name`` from the name of the folder or file being loaded, as the ``Implied`` strategy says."""

        if implied.strategy == ImpliedStrategy.FOLDER_NAME:
            module_load_info[field_name] = path.name
        elif implied.strategy == ImpliedStrategy.FILE_NAME:
            module_load_info[field_name] = self.name_form_file(path)

    def _append_to_info_dict(
        self,
        path: Path,
        model_load_info: dict,
        output_strategy: Optional[OutputStrategy] = None,
        field_name: Optional[str] = None,
        fixed_name: Optional[str] = None,
    ):
        """
        Merge the contents of a FLYNC file into a model load-info dict.

        Opens the file at ``path``, registers it as a document, and merges its parsed YAML content into ``model_load_info``.
        The merge behavior depends on ``output_strategy``:

        - ``OMMIT_ROOT``: assigns the raw content to ``model_load_info[field_name]``.
        - ``FIXED_ROOT``: assigns only the ``fixed_name`` key of the content.
        - Default: updates ``model_load_info`` with all top-level keys.

        Does nothing when ``path`` is not a file or is not a recognized FLYNC file extension.

        Args:
            path (Path): Path to the FLYNC YAML file.
            model_load_info (dict): Accumulator dict; updated in place.
            output_strategy (OutputStrategy | None): Optional output strategy that controls how the file content is merged.
            field_name (str | None): Target key in ``model_load_info`` for ``OMMIT_ROOT`` / ``FIXED_ROOT`` strategies.
            fixed_name (str | None): Key inside the file content to extract for ``FIXED_ROOT`` strategy.
        """

        if not path.is_file():
            return

        if not self.is_flync_file(path):
            logger.error("trying to load an unsupported file: %s", str(path))
            return

        uri: str = self.document_id_from_path(path)
        if uri not in self.documents:
            self._open_document(path)
        # a copy resolved for the active variant: validation prunes it, the parsed document stays intact
        content = self._document_content(uri)
        if content is None or content is ABSENT:
            return

        if output_strategy and OutputStrategy.OMMIT_ROOT in output_strategy:
            model_load_info[field_name] = content
        elif output_strategy and OutputStrategy.FIXED_ROOT in output_strategy:
            model_load_info[field_name] = content[fixed_name]
        else:
            model_load_info.update(content)
