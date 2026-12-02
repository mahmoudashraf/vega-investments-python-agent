import json
from importlib import metadata, resources

from vega_agent.auth import TOOLS


def test_installed_package_exposes_the_documented_entrypoint():
    package = metadata.distribution("vega-investments-python-agent")
    commands = {entry.name: entry for entry in package.entry_points}
    assert commands["vega-agent"].value == "vega_agent.app:serve"
    assert callable(commands["vega-agent"].load())


def test_typed_package_includes_the_business_contract():
    package = resources.files("vega_agent")
    assert package.joinpath("py.typed").is_file()
    contract = json.loads(package.joinpath("contract.json").read_text())
    assert {action["name"] for action in contract["actions"]} == TOOLS
    assert contract["version"] == "vega-agent-contract.v1"
