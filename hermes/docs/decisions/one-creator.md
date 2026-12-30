# One agent makes everything that is seen or heard

Status: in force for the agent team
Owner doc: agents/README.md "Each agent"; Creator's operating contract
(`agent.system_prompt` in `agents/creator/config.example.yaml`)

## Decision

- **`creator` makes pictures, films and sound.** They were three agents with a
  contract, a persona and a tool list each. They are one agent with one of each,
  and nobody makes them beside it.
- **Nobody advises on a piece.** The adviser that wrote directions for the three is
  gone: whoever makes a piece has the idea for it, looks at it and answers for it.
- **An idea that ends in words is the Assistant's**: a name, a plan, a story, what
  to make at all. It reads the person's records, so it knows what they settled and
  what they turned down.
- **It leads on the model its hardest work needs** (Opus 5.6). A lead for each kind
  of piece is what kept the three apart.
- **What holds for every piece is said once, and each craft has a section.** So its
  contract may be longer than another agent's: 9,500 characters, where 5,500 is the
  limit for one craft.
- **A number a day holds each kind of generation**, as it did in the three:
  pictures, clips, films watched and sounds heard.

## Why

- A film needs pictures, a voice, music and effects. The agent that made films had
  the tools of the other two already, since a colleague's answer comes in a later
  turn and only in the person's own chat. The same tools had three doors.
- The person had to know the door. A cover with its jingle, or a picture that is to
  move next, was asked of two agents, neither of which saw what the other had made.
- An adviser beside them was tried too. Advice from an agent that makes nothing
  costs a turn and is not asked for. Put blind beside others on the same eight
  requests for ideas, it had none of 24 votes; the Assistant with one short
  section in its contract had 16, and an agent rebuilt for ideas alone had 8.
- The three contracts said the same things three times: to look at the subject first,
  to hand over a finished piece in the turn that asked, to check it as the one who
  gets it would. Together they had 15,700 characters; one says it all in 9,400.
- Put blind beside the three on their own requests, the one agent held level: five
  pictures of ten were its better ones by most of three judges; of nine sounds none
  was worse, and a long narration clearly better; of three films one was better and
  none worse. What a request asked of two crafts came out of one idea, which three
  agents could not give.
- The price is the lead model's: the pictures and sounds took about 1.4 times the
  tokens, on a model that costs more a token. One door is worth it as long as the
  subscription carries that.

## Do not

- Split a craft off again because its section wants another line. What only some
  requests need is a skill, and a skill is earned ([core-agents.md](core-agents.md)).
- Put an adviser or a checker beside it. A second opinion on a piece is a request to
  Creator to judge it, in a chat that did not make it.
- Move its lead to a cheaper model for the pictures' and sounds' sake without a
  blind comparison of films drawn as a page
  ([creator-family-model-split.md](creator-family-model-split.md)).
