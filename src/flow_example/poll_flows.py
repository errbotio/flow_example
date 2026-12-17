from errbot import BotFlow, FlowRoot, botflow


class PollFlows(BotFlow):
    """Conversation flows related to polls."""

    @botflow
    def poll_setup(self, flow: FlowRoot):
        """This is a flow that can set up a poll automatically."""

        def has_more_options(context) -> bool:
            return bool(context.get("options"))

        # setup Flow
        poll_created = flow.connect("poll_new", predicate=lambda ctx: "title" in ctx, auto_trigger=True)

        # add options
        option_added = poll_created.connect("poll_addoption", predicate=has_more_options)
        option_added.connect(option_added, predicate=has_more_options)  # loop on itself

        option_added.connect(
            "poll_start",
            predicate=lambda ctx: not has_more_options(ctx) and bool(ctx.get("start", False)),
        )
