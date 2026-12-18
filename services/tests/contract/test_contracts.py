"""Contract checks: GraphQL schema snapshot, OpenAPI documents, gRPC stubs in sync with the proto."""

import json
import os
import pathlib
import subprocess
import sys
import tempfile

from openapi_spec_validator import validate

HERE = pathlib.Path(__file__).parent
SERVICES = HERE.parent.parent
OUT = os.environ.get("CONTRACT_OUT")  # proof folder for openapi.json, optional


def test_graphql_schema_matches_snapshot():
    from bff.schema import schema

    snapshot = HERE / "schema.graphql"
    sdl = schema.as_str() + "\n"
    if os.environ.get("UPDATE_SNAPSHOT") or not snapshot.exists():
        snapshot.write_text(sdl, encoding="utf-8", newline="\n")
    assert sdl == snapshot.read_text(encoding="utf-8"), "GraphQL schema changed: review, then UPDATE_SNAPSHOT=1"


def test_openapi_documents_are_valid():
    from bff.main import app as bff
    from invoicing.main import app as invoicing
    from payroll.main import app as payroll
    from search.main import app as search

    docs = {
        name: app.openapi()
        for name, app in {"payroll": payroll, "invoicing": invoicing, "search": search, "bff": bff}.items()
    }
    for doc in docs.values():
        validate(doc)
    assert "/payroll/runs" in docs["payroll"]["paths"] and "post" in docs["payroll"]["paths"]["/payroll/runs"]
    assert "/search" in docs["search"]["paths"]
    if OUT:
        pathlib.Path(OUT).write_text(json.dumps(docs, indent=2), encoding="utf-8")


def test_grpc_stubs_match_proto():
    from payrollsuite.invoicing.v1 import invoicing_pb2 as pb

    method = pb.DESCRIPTOR.services_by_name["InvoicingService"].methods_by_name["IssueInvoice"]
    assert method.input_type.full_name == "payrollsuite.invoicing.v1.IssueInvoiceRequest"
    assert method.output_type.full_name == "payrollsuite.invoicing.v1.IssueInvoiceResponse"
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            [
                sys.executable,
                "-m",
                "grpc_tools.protoc",
                "-I",
                str(SERVICES.parent / "proto"),
                f"--python_out={tmp}",
                f"--grpc_python_out={tmp}",
                str(SERVICES.parent / "proto/payrollsuite/invoicing/v1/invoicing.proto"),
            ],
            check=True,
        )
        for name in ("invoicing_pb2.py", "invoicing_pb2_grpc.py"):
            fresh = (pathlib.Path(tmp) / "payrollsuite/invoicing/v1" / name).read_text()
            assert fresh == (SERVICES / "payrollsuite/invoicing/v1" / name).read_text(), f"{name} is stale"
