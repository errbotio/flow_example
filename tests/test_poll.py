import importlib.metadata
import time
from pathlib import Path

import pytest
from errbot.utils import entry_point_plugins, find_roots

from flow_example import Poll, PollFlows
from flow_example.poll import BAR_WIDTH, drawbar

pytest_plugins = ["errbot.backends.test"]


def _wait_for_flow_end(testbot, timeout: float = 2.0) -> None:
    deadline = time.monotonic() + timeout
    while testbot.bot.flow_executor.in_flight and time.monotonic() < deadline:
        time.sleep(0.01)


class TestPackaging:
    def test_entry_point_registered(self):
        eps = importlib.metadata.entry_points(group="errbot.plugins")
        names = [ep.name for ep in eps]
        assert "flow_example" in names

        ep = next(ep for ep in eps if ep.name == "flow_example")
        plugin_cls = ep.load()
        assert plugin_cls is Poll
        assert PollFlows.__name__ == "PollFlows"

    def test_entry_point_discovers_plug_and_flow_files(self):
        paths = entry_point_plugins("errbot.plugins")
        plug_files = [Path(p) / "poll.plug" for p in paths if (Path(p) / "poll.plug").exists()]
        flow_files = [Path(p) / "poll.flow" for p in paths if (Path(p) / "poll.flow").exists()]
        assert plug_files, "Expected poll.plug to be discoverable via errbot.plugins entry point"
        assert flow_files, "Expected poll.flow to be discoverable via errbot.plugins entry point"

    def test_repo_root_discovers_plug_and_flow_files(self):
        repo_root = Path(__file__).resolve().parent.parent
        expected = str(repo_root / "src" / "flow_example")
        assert expected in find_roots(str(repo_root))
        assert expected in find_roots(str(repo_root), "*.flow")


class TestDrawbar:
    @pytest.mark.parametrize(
        ("value", "max_value", "expected"),
        [
            (0, 0, "[" + "▒" * BAR_WIDTH + "]"),
            (0, 5, "[" + "▒" * BAR_WIDTH + "]"),
            (1, 2, "[████████▒▒▒▒▒▒▒]"),
            (3, 3, "[" + "█" * BAR_WIDTH + "]"),
        ],
    )
    def test_drawbar(self, value, max_value, expected):
        assert drawbar(value, max_value) == expected


class TestPollCommands:
    def test_plugin_and_flow_loaded(self, testbot):
        testbot.push_message("!status plugins")
        assert "Poll" in testbot.pop_message()

        testbot.push_message("!flows list")
        assert "poll_setup" in testbot.pop_message()

        testbot.push_message("!flows show poll_setup")
        flow_diagram = testbot.pop_message()
        assert "poll_new" in flow_diagram
        assert "poll_addoption" in flow_diagram
        assert "poll_start" in flow_diagram

        testbot.push_message("!help Poll")
        help_text = testbot.pop_message()
        assert "poll new" in help_text
        assert "poll vote" in help_text

    def test_empty_poll_commands_errors(self, testbot):
        testbot.push_message("!poll")
        assert "No polls found" in testbot.pop_message()

        testbot.push_message("!poll list")
        assert "No polls found" in testbot.pop_message()

        testbot.push_message("!poll new")
        assert "usage: !poll new <poll_title>" in testbot.pop_message()

        testbot.push_message("!poll addoption")
        assert "usage: !poll addoption <poll_option>" in testbot.pop_message()

        testbot.push_message("!poll addoption Orphan")
        assert "No poll in progress" in testbot.pop_message()

        testbot.push_message("!poll remove")
        assert "usage: !poll remove <poll_title>" in testbot.pop_message()

        testbot.push_message("!poll remove Missing")
        assert "That poll does not exist" in testbot.pop_message()

        testbot.push_message("!poll start")
        assert "usage: !poll start <poll_title>" in testbot.pop_message()

        testbot.push_message("!poll start Missing")
        assert "Poll not found" in testbot.pop_message()

        testbot.push_message("!poll show")
        assert "No active poll" in testbot.pop_message()

        testbot.push_message("!poll stop")
        assert "No active poll" in testbot.pop_message()

        testbot.push_message("!poll vote 1")
        assert "No active poll" in testbot.pop_message()

    def test_interactive_poll_lifecycle(self, testbot):
        testbot.push_message("!poll new Favorite language")
        assert testbot.pop_message() == "Poll created. Use !poll addoption to add options."
        hint = testbot.pop_message()
        assert "poll_setup" in hint
        assert "!poll addoption" in hint

        testbot.push_message("!poll addoption Python")
        assert testbot.pop_message() == 'Option "Python" added.'
        hint = testbot.pop_message()
        assert "poll_setup" in hint
        assert "!poll start" in hint

        testbot.push_message("!poll addoption Python")
        assert "Option already exists" in testbot.pop_message()

        testbot.push_message("!poll addoption Rust")
        assert testbot.pop_message() == 'Option "Rust" added.'
        hint = testbot.pop_message()
        assert "poll_setup" in hint

        testbot.push_message("!poll")
        assert testbot.pop_message() == "All Polls:\nFavorite language"

        testbot.push_message("!poll start Favorite language")
        started = testbot.pop_message()
        assert "Favorite language" in started
        assert "1. Python (0 votes)" in started
        assert "2. Rust (0 votes)" in started

        _wait_for_flow_end(testbot)
        assert not testbot.bot.flow_executor.in_flight

        testbot.push_message("!poll list")
        assert testbot.pop_message() == "All Polls:\nFavorite language *"

        testbot.push_message("!poll start Favorite language")
        assert "is currently running" in testbot.pop_message()

        testbot.push_message("!poll show")
        shown = testbot.pop_message()
        assert "1. Python (0 votes)" in shown
        assert "2. Rust (0 votes)" in shown

        testbot.push_message("!poll vote")
        assert "usage: !poll vote <option_number>" in testbot.pop_message()

        testbot.push_message("!poll vote abc")
        assert "numerical index" in testbot.pop_message()

        testbot.push_message("!poll vote 0")
        assert "between 1 and 2" in testbot.pop_message()

        testbot.push_message("!poll vote 3")
        assert "between 1 and 2" in testbot.pop_message()

        testbot.push_message("!poll vote 1")
        voted = testbot.pop_message()
        assert "1. Python (1 votes)" in voted
        assert "2. Rust (0 votes)" in voted

        testbot.push_message("!poll vote 1")
        assert "You have already voted." in testbot.pop_message()

        testbot.push_message("!poll stop")
        stopped = testbot.pop_message()
        assert "Poll finished, final results:" in stopped
        assert "1. Python (1 votes)" in stopped

        testbot.push_message("!poll show")
        assert "No active poll" in testbot.pop_message()

        testbot.push_message("!poll remove Favorite language")
        assert testbot.pop_message() == "Poll removed."

        testbot.push_message("!poll list")
        assert "No polls found" in testbot.pop_message()

    def test_vote_on_poll_without_options_and_remove_active_poll(self, testbot):
        testbot.push_message("!poll new Empty")
        assert testbot.pop_message() == "Poll created. Use !poll addoption to add options."
        testbot.pop_message()  # flow hint

        testbot.push_message("!flows stop poll_setup")
        testbot.pop_message()

        testbot.push_message("!poll start Empty")
        assert testbot.pop_message() == "Empty"

        testbot.push_message("!poll vote 1")
        assert "no options to vote for" in testbot.pop_message()

        testbot.push_message("!poll remove Empty")
        assert testbot.pop_message() == "Poll removed."

        testbot.push_message("!poll show")
        assert "No active poll" in testbot.pop_message()


class TestPollFlows:
    def test_manual_flow_start_with_empty_context(self, testbot):
        testbot.push_message("!flows start poll_setup")
        first = testbot.pop_message()
        second = testbot.pop_message()
        combined = f"{first}\n{second}"
        assert "Flow poll_setup started" in combined
        assert "You are in the flow poll_setup" in combined
        assert "!poll new" in combined
        assert len(testbot.bot.flow_executor.in_flight) == 1

        testbot.push_message("!poll new Weekend")
        assert testbot.pop_message() == "Poll created. Use !poll addoption to add options."
        assert "!poll addoption" in testbot.pop_message()

        testbot.push_message("!poll addoption Hiking")
        assert testbot.pop_message() == 'Option "Hiking" added.'
        assert "!poll start" in testbot.pop_message()

        testbot.push_message("!poll start")
        started = testbot.pop_message()
        assert "Weekend" in started
        assert "1. Hiking (0 votes)" in started

        _wait_for_flow_end(testbot)
        assert not testbot.bot.flow_executor.in_flight

    def test_automated_flow_with_initial_title_pauses_for_options(self, testbot):
        testbot.push_message('!flows start poll_setup {"title": "Lunch"}')
        first = testbot.pop_message()
        second = testbot.pop_message()
        combined = f"{first}\n{second}"
        assert "Flow poll_setup started" in combined
        assert "You are in the flow poll_setup" in combined
        assert "!poll addoption" in combined
        assert len(testbot.bot.flow_executor.in_flight) == 1

        testbot.push_message("!poll addoption Pizza")
        assert testbot.pop_message() == 'Option "Pizza" added.'
        hint = testbot.pop_message()
        assert "!poll addoption" in hint
        assert "!poll start" in hint

        testbot.push_message("!poll addoption Sushi")
        assert testbot.pop_message() == 'Option "Sushi" added.'
        assert "poll_setup" in testbot.pop_message()

        testbot.push_message("!poll start")
        started = testbot.pop_message()
        assert "Lunch" in started
        assert "1. Pizza (0 votes)" in started
        assert "2. Sushi (0 votes)" in started

        _wait_for_flow_end(testbot)
        assert not testbot.bot.flow_executor.in_flight

    def test_flow_graph_and_predicates(self, testbot):
        flow_root = testbot.bot.flow_executor.flow_roots["poll_setup"]
        assert "poll_new" in flow_root.auto_triggers

        (new_pred, poll_created) = flow_root.children[0]
        assert poll_created.command == "poll_new"
        assert new_pred({"title": "Lunch"}) is True
        assert new_pred({}) is False

        (opt_pred, option_added) = poll_created.children[0]
        assert option_added.command == "poll_addoption"
        assert opt_pred({"options": ["Pizza"]}) is True
        assert opt_pred({"options": []}) is False
        assert opt_pred({}) is False

        child_map = {node.command: (pred, node) for pred, node in option_added.children}
        assert set(child_map) == {"poll_addoption", "poll_start"}

        loop_pred, loop_node = child_map["poll_addoption"]
        assert loop_node is option_added
        assert loop_pred({"options": ["Sushi"]}) is True
        assert loop_pred({"options": []}) is False

        start_pred, _ = child_map["poll_start"]
        assert start_pred({"options": [], "start": True}) is True
        assert start_pred({"options": ["Sushi"], "start": True}) is False
        assert start_pred({"options": [], "start": False}) is False
