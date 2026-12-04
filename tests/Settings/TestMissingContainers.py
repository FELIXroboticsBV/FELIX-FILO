# Copyright (c) 2026 FELIX Robotics
# Cura is released under the terms of the LGPLv3 or higher.

import configparser
import unittest.mock

import pytest

from cura.Settings.CuraContainerStack import CuraContainerStack

# An extruder saved by an older FELIX Filo, referring to a material that was removed in a later version.
OUTDATED_EXTRUDER = """[general]
version = 6
name = Left Extruder
id = felixpro3_extruder_0 #2

[metadata]
setting_version = 27
type = extruder_train
position = 0
machine = FELIX Pro 3
enabled = True

[containers]
0 = felixpro3_extruder_0 #2_user
1 = empty_quality_changes
2 = empty_intent
3 = empty_quality
4 = Extrudr_GreenTECPro_Silver_175
5 = felixpro3_0.35b
6 = felixpro3_extruder_0 #2_settings
7 = felixpro3_extruder_0
"""

EXISTING_IDS = {"felixpro3_extruder_0 #2_user", "felixpro3_0.35b", "felixpro3_extruder_0 #2_settings", "felixpro3_extruder_0",
                "empty_quality_changes", "empty_intent", "empty_quality", "empty_material", "empty_variant"}


@pytest.fixture
def stack():
    registry = unittest.mock.MagicMock()
    registry.findContainersMetadata = lambda id: [{"id": id}] if id in EXISTING_IDS else []
    application = unittest.mock.MagicMock(SettingVersion = 27)
    with unittest.mock.patch("UM.Settings.ContainerRegistry.ContainerRegistry.getInstance", return_value = registry), \
         unittest.mock.patch("UM.Application.Application.getInstance", return_value = application):
        CuraContainerStack.stacks_with_missing_containers.clear()
        yield CuraContainerStack("test_stack")
    CuraContainerStack.stacks_with_missing_containers.clear()


def _containers(serialized: str) -> dict:
    parser = configparser.ConfigParser(interpolation = None)
    parser.read_string(serialized)
    return dict(parser["containers"])


def test_missingMaterialIsReplaced(stack):
    result = stack._replaceMissingContainers(OUTDATED_EXTRUDER)

    containers = _containers(result)
    assert containers["4"] == "empty_material"
    # Everything else is kept as it was.
    assert {k: v for k, v in containers.items() if k != "4"} == {k: v for k, v in _containers(OUTDATED_EXTRUDER).items() if k != "4"}
    assert "felixpro3_extruder_0 #2" in CuraContainerStack.stacks_with_missing_containers


def test_missingVariantIsReplaced(stack):
    EXISTING_IDS.add("Extrudr_GreenTECPro_Silver_175")
    try:
        result = stack._replaceMissingContainers(OUTDATED_EXTRUDER.replace("felixpro3_0.35b", "removed_nozzle"))
    finally:
        EXISTING_IDS.discard("Extrudr_GreenTECPro_Silver_175")

    assert _containers(result)["5"] == "empty_variant"
    assert _containers(result)["4"] == "Extrudr_GreenTECPro_Silver_175"


def test_nothingMissingIsUnchanged(stack):
    EXISTING_IDS.add("Extrudr_GreenTECPro_Silver_175")
    try:
        assert stack._replaceMissingContainers(OUTDATED_EXTRUDER) == OUTDATED_EXTRUDER
    finally:
        EXISTING_IDS.discard("Extrudr_GreenTECPro_Silver_175")
    assert not CuraContainerStack.stacks_with_missing_containers


def test_definitionAndUserContainersAreNotReplaced(stack):
    # Only profiles, materials and nozzles get a fallback. A missing definition is a real problem and should still be reported.
    serialized = OUTDATED_EXTRUDER.replace("4 = Extrudr_GreenTECPro_Silver_175", "4 = empty_material").replace("7 = felixpro3_extruder_0", "7 = removed_definition")
    assert stack._replaceMissingContainers(serialized) == serialized


@pytest.mark.parametrize("old, new", [("version = 6", "version = 5"), ("setting_version = 27", "setting_version = 20")])
def test_olderFormatsAreLeftToTheVersionUpgrade(stack, old, new):
    serialized = OUTDATED_EXTRUDER.replace(old, new)
    assert stack._replaceMissingContainers(serialized) == serialized
