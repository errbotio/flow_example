from errbot import BotPlugin, CommandError, botcmd

BAR_WIDTH = 15


def drawbar(value: int, max_value: int) -> str:
    """Render a proportional progress bar for poll vote counts."""
    value_in_chr = round(value * BAR_WIDTH / max_value) if max_value else 0
    return f"[{'█' * value_in_chr}{'▒' * (BAR_WIDTH - value_in_chr)}]"


class Poll(BotPlugin):
    """Polling plugin demonstrating Errbot conversation flows."""

    active_poll: str | None = None

    def activate(self) -> None:
        super().activate()
        self.active_poll = None

    @botcmd
    def poll(self, mess, args):
        """List all polls."""
        return self.poll_list(mess, args)

    @botcmd(syntax="<poll name>")
    def poll_new(self, mess, args):
        """Create a new poll."""
        title = mess.ctx["title"] if "title" in mess.ctx else args

        if not title:
            raise CommandError("usage: !poll new <poll_title>")

        options: dict[str, int] = {}
        voted: list[str] = []
        mess.ctx["current_poll"] = (title, options, voted)
        self[title] = (options, voted)

        return "Poll created. Use !poll addoption to add options."

    @botcmd(syntax="<poll option>")
    def poll_addoption(self, mess, args):
        """Add an option to the currently running poll."""
        option = mess.ctx["options"].pop() if mess.ctx.get("options") else args

        if not option:
            raise CommandError("usage: !poll addoption <poll_option>")

        if "current_poll" not in mess.ctx:
            raise CommandError("No poll in progress. Use !poll new <poll_title> first.")

        title, options, voted = mess.ctx["current_poll"]

        if option in options:
            raise CommandError("Option already exists. Use !poll show to see all options.")

        options[option] = 0
        self[title] = (options, voted)

        return f'Option "{option}" added.'

    @botcmd
    def poll_remove(self, mess, args):
        """Remove a poll."""
        title = args

        if not title:
            raise CommandError("usage: !poll remove <poll_title>")

        try:
            del self[title]
            if self.active_poll == title:
                self.active_poll = None
            return "Poll removed."
        except KeyError:
            raise CommandError("That poll does not exist. Use !poll list to see all polls.")

    @botcmd
    def poll_list(self, mess, args):
        """List all polls."""
        if len(self) > 0:
            return "All Polls:\n" + "\n".join(title + (" *" if title == self.active_poll else "") for title in self)
        raise CommandError("No polls found. Use !poll new to add one.")

    @botcmd
    def poll_start(self, mess, args):
        """Start a saved poll."""
        if self.active_poll is not None:
            raise CommandError(f'"{self.active_poll}" is currently running, use !poll stop to finish it.')

        title = args
        if not title:
            if "title" in mess.ctx:
                title = mess.ctx["title"]
            elif "current_poll" in mess.ctx:
                title = mess.ctx["current_poll"][0]

        if not title:
            raise CommandError("usage: !poll start <poll_title>")

        if title not in self:
            raise CommandError("Poll not found. Use !poll list to see all polls.")

        self.reset_poll(title)
        self.active_poll = title

        return self.format_poll(title)

    @botcmd
    def poll_stop(self, mess, args):
        """Stop the currently running poll."""
        if not self.active_poll:
            raise CommandError("No active poll. Use !poll start to start a poll.")

        result = "Poll finished, final results:\n"
        result += self.format_poll(self.active_poll)

        self.reset_poll(self.active_poll)
        self.active_poll = None

        return result

    @botcmd
    def poll_show(self, mess, args):
        """Show the currently running poll."""
        if not self.active_poll:
            raise CommandError("No active poll. Use !poll start to start a poll.")

        return self.format_poll(self.active_poll)

    @botcmd
    def poll_vote(self, mess, args):
        """Vote for the currently running poll."""
        if not self.active_poll:
            raise CommandError("No active poll. Use !poll start to start a poll.")

        index = args

        if not index:
            raise CommandError("usage: !poll vote <option_number>")

        if not index.isdigit():
            raise CommandError("Please vote using the numerical index of the option.")

        poll = self[self.active_poll]
        options, usernames = poll

        if not options:
            raise CommandError("This poll has no options to vote for.")

        option_index = int(index)
        if option_index > len(options) or option_index < 1:
            raise CommandError(f"Please choose a number between 1 and {len(options)} (inclusive).")

        option = list(options.keys())[option_index - 1]
        username = mess.frm.person

        if username in usernames:
            raise CommandError("You have already voted.")

        usernames.append(username)
        options[option] += 1
        self[self.active_poll] = poll

        return self.format_poll(self.active_poll)

    def format_poll(self, title: str) -> str:
        poll = self[title]
        options, _usernames = poll

        total_votes = sum(options.values())

        result = f"{title}\n"
        for index, (option, votes) in enumerate(options.items(), start=1):
            result += f"{drawbar(votes, total_votes)} {index}. {option} ({votes} votes)\n"

        return result.strip()

    def reset_poll(self, title: str) -> None:
        poll = self[title]
        options, usernames = poll

        for option in options:
            options[option] = 0

        usernames.clear()

        self[title] = poll
