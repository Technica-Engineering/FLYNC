from .diagnostics import Diagnostic
from .ids import ObjectId
from .objects import SemanticObject
from .source import SourceRef


def analyze_document(doc) -> tuple[
    list[SemanticObject],
    dict[ObjectId, SourceRef],
    dict[ObjectId, set[ObjectId]],
    list[Diagnostic],
]:
    """Analyze a document and extract semantic information.

    Args:
        doc: The document object to be analyzed.

    Returns:
        tuple: A 4-tuple containing:
            - list[:class:`~flync.sdk.workspace.objects.SemanticObject`]: \
            Extracted semantic objects.

            - dict[:class:`~flync.sdk.workspace.ids.ObjectId`, \
            :class:`~flync.sdk.workspace.source.SourceRef`]: Mapping of \
            object IDs to source references.

            - dict[:class:`~flync.sdk.workspace.ids.ObjectId`, \
            set[:class:`~flync.sdk.workspace.ids.ObjectId`]]: Dependency \
            graph mapping each object ID to a set of dependent object IDs.

            - list[:class:`~flync.sdk.workspace.diagnostics.Diagnostic`]: \
            List of diagnostics generated during analysis.
    """
    # PLACEHOLDER — you will replace this
    return [], {}, {}, []
