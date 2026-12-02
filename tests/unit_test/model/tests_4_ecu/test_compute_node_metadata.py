from flync.model.flync_4_ecu import ComputeNode
from flync.model.flync_4_metadata import EmbeddedMetadata


def test_positive_compute_node_metadata(embedded_metadata_entry):
    compute_node = ComputeNode.model_validate(
        {
            "name": "node1",
            "compute_node_metadata": embedded_metadata_entry,
        }
    )
    assert isinstance(compute_node, ComputeNode)
    assert isinstance(compute_node.compute_node_metadata, EmbeddedMetadata)
    assert compute_node.compute_node_metadata.target_system == "every"


def test_positive_nested_compute_node_metadata(embedded_metadata_entry):
    compute_node = ComputeNode.model_validate(
        {
            "name": "node_outer",
            "compute_nodes": [
                {
                    "name": "node_inner",
                    "compute_node_metadata": embedded_metadata_entry,
                }
            ],
        }
    )
    nested_node = compute_node.compute_nodes[0]
    assert isinstance(nested_node, ComputeNode)
    assert isinstance(nested_node.compute_node_metadata, EmbeddedMetadata)
    assert nested_node.compute_node_metadata.target_system == "every"
