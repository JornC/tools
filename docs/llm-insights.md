# Working with what an LLM tells you

How to read, check and pass on what an LLM or a coding agent finds for you. This is guidance, not a
rule that anyone enforces.

LLMs are good at finding things. They read logs, code and metrics fast, and come back with a
conclusion. Used well, they supercharge what people can do and how they work together: you
understand more, faster, and you have better answers for the people you work with. This guide is
about the step that gets you there: understanding what the LLM found, and telling others.

Mostly it is about one habit: being a relay. Someone asks you a question, you put it to an LLM, and
you paste its answer back without working it out yourself. It is easy to fall into, and it is in
nobody's interest. It is also one of the things that creates a lot of resistance to LLMs and agents.

Some resistance to LLMs and agents is warranted, but this is one of the least interesting reasons
for it. It says nothing about the tools, only about how they were used, and that can be fixed by
helping people use them well. This guide is meant to help with that. Once LLMs and agents are used
well, the resistance that is left can be about the tools themselves: sane criticism and caveats that
are useful in the long run, instead of shunning the tools because they were used badly.

## What goes wrong

An LLM's answer is hard to read, even when it is right. It explains things in a way that people do
not quite follow. It makes up words, it has rhetorical and structural tics that get annoying fast,
and it can state nonsense with full confidence. It is also long: it explains, repeats and adds
notes, and the reader pays for every line. An answer like that needs interpreting before it is of
use to anyone.

People who really want to understand what is going on can get there with an LLM. They talk to it,
ask it pointed questions, notice what does not add up, and steer it until the answer is both right
and complete. That back and forth is where the understanding comes from.

If you relay, you hand that work to the person you are talking to. They now have to steer the LLM
through you, one message at a time. That is slower and harder for them than doing it themselves, and
it is work you should have done before you replied.

It also says something about your own part in the conversation. A conversation that someone could
have had with the LLM directly does not need you in it, and people notice that. What you can bring
is what the LLM lacks: you know the system and the team, you know what the question was really
about, you can tell a good answer from a bad one, and you can say what it means here. That is what
makes you worth talking to. The LLM is the tool and you are the one using it. It should make you
better at your part of the conversation, not take it over.

And then there is plain good manners: talk to people in your own voice and with your own thinking,
not in the LLM's.

## Why it matters

Nobody gains from the back and forth. LLVM's [AI tool
policy](https://llvm.org/docs/AIToolPolicy.html) has a good word for sending people LLM output you
have not worked through yourself: it is *extractive*. It takes work from them, the work of making
sense of it, that you should have done. And it does not help you grow: you learn nothing about the
system, and the next question is just as hard. It is disrespectful to everyone involved, including
yourself.

It is also very easy to fall into. The answer comes fast and looks finished, and passing it on feels
like helping. It is most tempting when you do not know the subject well, which is when understanding
it matters most. So learn to notice it in yourself: you paste a question in and the answer out, you
could not answer a follow-up without asking the LLM again, or your message uses words you would not
use yourself. When you notice it, stop and work it out, or say that you do not know yet. When you
notice it afterwards, say so: "I passed that on without checking it. This is what I actually know."
Nobody is blamed for that.

And it has a cost for everyone who uses LLMs. Having to talk to a machine through a colleague makes
people wary of anyone who uses an LLM, also of the people who use it well, and that tends to end in
control: having to declare every use, rules on which LLMs you may use and when, or no LLMs at all.
Open source projects show where this goes. Most of the projects below, which welcome LLMs, now ask
you to declare when you used one, and some, such as [Zig](https://ziglang.org/code-of-conduct/) and
[Gentoo](https://wiki.gentoo.org/wiki/Project:Council/AI_policy), have banned LLM output altogether.
Not acting like a machine yourself is how to avoid that.

## How

- Ask for the mechanism, not the verdict: what happens, step by step, and which record shows each
  step.
- For each claim, ask whether it saw it or inferred it, and mark the inferred ones. Ask what record
  would prove it wrong, and whether it looked at that record.
- Check the key step yourself: open the log line, the code, the metric.
- Explain it in your own words, without looking, to yourself or to a colleague. Where you get stuck,
  you do not understand it yet. Go back to that part.
- Use the team's words for things, not the model's.
- Write "I did" only for what you can explain step by step. An agent may have done the steps, but
  you should know what it did and why.
- Then write your message yourself, and keep it short: what you did, what you saw, what you
  conclude, and what you did not check.
- If you get a question you cannot answer, say so: "I don't know yet, I'll find out." Then find out,
  and understand the answer before you send it.

## It takes time, and that is the job

Understanding what the model found can take longer than it took the model to find it. Even if 70% of
the job becomes trying to understand the precise mechanisms which drive LLM utterances, doing so IS
the job.

The model makes searching fast. It does not make understanding unnecessary. Your understanding is
what the team relies on: it lets you answer questions, spot the wrong part, and decide what to do.
And it adds up. Each mechanism you work out teaches you the system, and the next question goes
faster. That is what an LLM should do for you: make you better at your work, not only faster at it.
If you only pass answers on, that never happens.

## When you share LLM text

Sometimes the model's own text is worth sharing, such as a long analysis. Then:

- Put your own short summary on top, in your own words.
- Label the model's text as such, and keep it apart. For example, a pull request can have the
  author's words on top, and a collapsed section marked as LLM-written below.
- Never present it as your own.

## Where this comes from

None of this is new. This guide follows the AI policies of several large open source projects. They
welcome LLMs, and they ask for the same things this guide does.

[LLVM](https://llvm.org/docs/AIToolPolicy.html) lets contributors use any tool they like, as long as
there is a human in the loop who reviews everything and takes full responsibility for it. That
person must be able to answer questions about the work themselves. Pull request descriptions must be
written by a person, so that the contributor understands the change well enough to explain it in
their own words. Other LLM text must be marked as such and kept apart from the person's own text.
LLVM calls unreviewed LLM output sent to others an *extractive* contribution: it takes review work
from them that the sender should have done. It also notes that passing a reviewer's feedback to an
LLM helps nobody grow.

[Ghostty](https://github.com/ghostty-org/ghostty/blob/main/AI_POLICY.md) is written with plenty of
AI help, and says plainly that its rules are not against AI: the problem is the people who use it
badly, not the tools. Anyone who uses AI must understand the work well enough to explain it without
the AI's help. Issues and discussions may use AI, but a person must review and edit the text first,
because AI tends to be verbose and noisy. Ghostty calls low-effort work rude and disrespectful,
because it puts the burden of checking it on someone else.

[curl](https://curl.se/dev/contribute.html#on-ai-use-in-curl) accepts code written with AI help, as
long as it meets the usual standards. For reports, it asks you to check every AI finding yourself,
because AI tools often get things wrong or make them up. If the problem is real, write the report
yourself and explain it as you understood it, instead of pasting the AI's version, which tends to be
wordy and off the point. Its rule of thumb: if someone can tell that AI helped, there is more work
to do.

[rust-analyzer](https://github.com/rust-lang/rust-analyzer/blob/master/AI_POLICY.md) allows
AI-written code when a team member has agreed to review it, but expects comments to be written by
people. Issues should describe the problem in your own words, and you should be able to explain a
pull request, and answer questions about it, in your own words too. If you want to share something
an AI said, put it in a quote, mark it as AI, keep it short, and add your own comment on why it
matters.

[i3](https://github.com/i3/i3/blob/next/.github/CONTRIBUTING.md) accepts contributions made with AI
help, but calls it impolite to send an LLM's writing: they want to hear your own voice, and see that
you spent thought and time on your message. It also describes a good use of an assistant: ask it to
confirm and explain a bug, then check that explanation yourself by writing and testing your own fix.
The assistant saves you the mechanical steps, and you still understand the problem and the solution.
