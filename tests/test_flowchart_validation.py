"""Validation tests for imported Flowchart Studio documents."""
import unittest

from flowdesk.studios.flowchart import FlowchartStudio


class FlowchartDocumentValidationTests(unittest.TestCase):
    def test_accepts_valid_empty_diagram(self):
        nodes, connectors = FlowchartStudio._validate_diagram_data({
            "format": "flowdesk-flowchart",
            "version": 2,
            "nodes": [],
            "connectors": [],
        })
        self.assertEqual(nodes, [])
        self.assertEqual(connectors, [])

    def test_rejects_duplicate_node_ids(self):
        document = {
            "format": "flowdesk-flowchart",
            "nodes": [
                {"id": "same", "kind": "process"},
                {"id": "same", "kind": "decision"},
            ],
            "connectors": [],
        }
        with self.assertRaises(ValueError):
            FlowchartStudio._validate_diagram_data(document)

    def test_rejects_non_finite_node_positions(self):
        document = {
            "format": "flowdesk-flowchart",
            "nodes": [{"id": "a", "x": float("inf")}],
            "connectors": [],
        }
        with self.assertRaises(ValueError):
            FlowchartStudio._validate_diagram_data(document)

    def test_rejects_missing_connector_endpoints(self):
        document = {
            "format": "flowdesk-flowchart",
            "nodes": [{"id": "a"}, {"id": "b"}],
            "connectors": [{"source": "a", "target": "missing"}],
        }
        with self.assertRaises(ValueError):
            FlowchartStudio._validate_diagram_data(document)

    def test_rejects_unsupported_connector_style(self):
        document = {
            "format": "flowdesk-flowchart",
            "nodes": [{"id": "a"}, {"id": "b"}],
            "connectors": [{"source": "a", "target": "b", "style": "freehand"}],
        }
        with self.assertRaises(ValueError):
            FlowchartStudio._validate_diagram_data(document)


if __name__ == "__main__":
    unittest.main()
