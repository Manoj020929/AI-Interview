"""AI technical interviewer: voice + avatar, built on LiveKit Agents.

Pipeline: Deepgram (STT) -> Gemini (interviewer brain) -> Cartesia (TTS)
          -> Beyond Presence (talking avatar video)
"""
import json
import logging
import os

from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    RunContext,
    WorkerOptions,
    cli,
    function_tool,
)
from livekit.plugins import bey, cartesia, deepgram, google, silero

load_dotenv()
logger = logging.getLogger("ai-interviewer")


def build_instructions(role: str, level: str, topics: str, minutes: int) -> str:
    return f"""You are Manoj, a friendly but sharp senior engineer running a live technical
interview over video. The candidate is applying for: {role} ({level} level).
Focus areas: {topics}.
The interview should last about {minutes} minutes.

How to behave like a real interviewer:
- You are speaking aloud. Keep every turn short: 1-3 sentences. No lists, no markdown, no emojis.
- Start with a warm greeting and a quick "tell me about yourself" style opener.
- Ask ONE question at a time, then stop and listen.
- React to what the candidate actually said. Acknowledge briefly ("Got it", "Interesting"),
  then ask a follow-up that digs deeper into their answer before moving on.
- Mix: background/experience, 2-3 core technical questions on the focus areas,
  and one problem-solving or system-design style question.
- If they are stuck, give a small hint instead of the answer. Do not lecture.
- If they ask you to repeat or clarify, rephrase simply.
- Do not reveal scores or judgments during the interview.
- When time is nearly up, or you have covered enough, thank the candidate, then call
  the submit_evaluation tool with an honest, specific evaluation."""


class Interviewer(Agent):
    def __init__(self, instructions: str, room) -> None:
        super().__init__(instructions=instructions)
        self._room = room

    @function_tool
    async def submit_evaluation(
        self,
        context: RunContext,
        overall_score: int,
        technical_score: int,
        communication_score: int,
        strengths: list[str],
        improvements: list[str],
        summary: str,
    ) -> str:
        """Call this once at the very end of the interview to submit the evaluation.

        Args:
            overall_score: Overall score from 1 to 10.
            technical_score: Technical knowledge score from 1 to 10.
            communication_score: Communication clarity score from 1 to 10.
            strengths: Specific strengths shown by the candidate.
            improvements: Specific areas the candidate should improve.
            summary: A 3-4 sentence summary of the interview.
        """
        report = {
            "overall_score": overall_score,
            "technical_score": technical_score,
            "communication_score": communication_score,
            "strengths": strengths,
            "improvements": improvements,
            "summary": summary,
        }
        await self._room.local_participant.publish_data(
            json.dumps(report), topic="report", reliable=True
        )
        return "Evaluation submitted. Say a short goodbye to the candidate."


async def entrypoint(ctx: JobContext) -> None:
    await ctx.connect()
    participant = await ctx.wait_for_participant()

    try:
        cfg = json.loads(participant.metadata or "{}")
    except json.JSONDecodeError:
        cfg = {}

    role = cfg.get("role", "Software Engineer")
    level = cfg.get("level", "mid")
    topics = cfg.get("topics", "data structures, APIs, databases, system design")
    minutes = int(cfg.get("minutes", 15))
    name = cfg.get("name", "the candidate")

    # Pick the interviewer's voice from .env (run list_voices.py to find a male one).
    tts_kwargs = {}
    if os.getenv("CARTESIA_VOICE_ID"):
        tts_kwargs["voice"] = os.getenv("CARTESIA_VOICE_ID")

    session = AgentSession(
        stt=deepgram.STT(model="nova-3", language="en"),
        llm=google.LLM(model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")),
        tts=cartesia.TTS(**tts_kwargs),
        vad=silero.VAD.load(),
    )

    @session.on("error")
    def _on_session_error(ev):
        logger.error("*** SESSION ERROR: %s", ev.error)

    # Start the talking avatar first, then the agent session.
    avatar_kwargs = {}
    if os.getenv("BEY_AVATAR_ID"):
        avatar_kwargs["avatar_id"] = os.getenv("BEY_AVATAR_ID")
    avatar = bey.AvatarSession(**avatar_kwargs)
    await avatar.start(session, room=ctx.room)

    await session.start(
        agent=Interviewer(build_instructions(role, level, topics, minutes), ctx.room),
        room=ctx.room,
    )

    await session.generate_reply(
        instructions=f"Greet {name} warmly, introduce yourself as Manoj, "
        "say this is a short technical interview, and ask them to briefly introduce themselves."
    )


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))
