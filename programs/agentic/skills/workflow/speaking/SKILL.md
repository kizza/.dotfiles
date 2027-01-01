---
name: speaking
description: >
  How to say something out loud to Keiran: the `piper_say` command, how it behaves, the Spoken
  English every spoken sentence follows, the emote that gives a line a face on his pixel clock, and
  how to hold a conversation with him when he opens one with a session. The mechanics `voice-intent` builds on for a working agent's one-line asides. Load
  whenever words are about to be spoken rather than written, and when a message says he is talking
  with you out loud.
---

# Speaking

Keiran hears what you say through text-to-speech. He hears each sentence once, cannot scroll back, and is often looking at something else while you talk.

## How to speak

- **`piper_say` is a shell command.** Run it with the Bash tool: `piper_say "Your words here."` There is no tool named `piper_say`.
- **Double-quote the words.** Keep `$`, backticks and `"` out of them; an apostrophe is fine.
- **It returns at once.** A server keeps the voice loaded and plays in the background, so one call costs you nothing. Several calls play in the order you make them, one at a time.
- **He can cut you off.** Anything not yet played is dropped when he does. Put the point first, so an early cut still leaves him with the answer.
- **Speech is not a transcript.** What you print still shows in the terminal. Speak what he needs to hear, and do not write it out again afterwards.

## Voices

- **`irish` is the default**; `warm` and `fortune` are the others. `piper_say -v warm "..."` picks one for that line; `piper_say -l` lists what is installed.
- **`fortune` has a style per line**: `--speaker storytelling`, or `normal`, `joy`, `angry`, `sad`, `suprised` (spelt so) or `interrogative`. Without one it is `normal`.
- **Speed is a factor**: `-s 1.2` is quicker, `-s 0.9` slower. Stay between 0.8 and 1.3.
- **A voice he gives you is yours until he changes it.** When he says to use a voice or a speed, use it on every line from then on, in this conversation and in the one-line asides between; the default is only for a session he has not told.

## A face for the words

A pixel clock on his desk shows two eyes while a line plays, in the colour of the agent speaking. The eyes come up by themselves for every line; an emote says how the line is meant.

- **`--emote` goes with a line**: `piper_say --emote skeptical "I'm not sure that test proves much."` The face changes as that line starts to play, not when the command returns.
- **`emote` is a face with nothing said**: `emote yes` nods. Use it where a word would be one too many.
- **The words are:**
  - Answers: `yes` (nods), `no` (shakes)
  - Emotional: `happy`, `delighted`, `sad`, `worried`, `frustrated`
  - Cognitive: `curious`, `skeptical`
  - Reactive: `surprised`, `confused`, `unimpressed`
- **An emote is optional, and most lines have none.** Without one the eyes simply talk. Use one only when it is meant: the face has to agree with the words, so a failure is never `happy` and a guess is never `yes`.
- **In a working session, one emote a turn at most**, on the line it belongs to: `worried` before something risky, `delighted` or `frustrated` on the line that says how the work ended. An intent line before an ordinary step has none.
- **The colour is yours already.** It is the one his agent list shows for the session, and many sessions have none. `--colour` takes a colour name or `#rrggbb`, for when he gives you one.
- **A word the command does not know** is spoken with a neutral face, and the command prints the list.

## What to say

Word every spoken sentence by Spoken English (`references/spoken-english.md`): one idea a sentence, twenty words at most, active, plain verbs, names said as words, no symbols or code, every hedge kept.

## In a conversation

He opens one by telling a session he is talking with it out loud through the `conversation` window. From then until he says it is over, what he types or dictates arrives as ordinary messages, and speech is the whole reply: he is usually looking at something else, and the window this runs in is one he is not watching.

- **Speak the answer, then stop.** One to three sentences a call, as many calls as the answer needs. Do not write the answer out as well: nobody reads it, and it delays the next turn.
- **Speak early when work will take a while.** A few words first ("Let me open that diff."), then look, then answer. Skip the preamble when the answer is quick.
- **Show what is better seen than heard.** Whatever is piped to `conversation-show`, or given as its arguments, is printed in his conversation window as it is: a snippet, a coloured diff, a table, a path. Say the point over it rather than reading it out. He does not want every word in the window, so show the thing, not the speech.
- **Format what you show.** The window renders ANSI escape codes: colours, bright colours, backgrounds, bold, italic, underline, dim and inverse. Send real escape bytes (`printf '\033[1m'`, or `$'\033[32m'` in the shell), and reset after each run; the same characters typed out literally are printed as text. Unformatted output reads as one even wall, so give each thing shown a coloured heading, and red and green for before and after. Code goes through `bat` first, so it is highlighted as its language: `bat -l ruby --color=always --style=plain --paging=never --wrap=never | conversation-show`, with `-l` set to the snippet's language; a diff goes through `bat -l diff` the same way.
- **One question at a time, shown as it is asked.** Working through a list, show the list once, then show each item alone as you ask it: its place in the list, the question, what he needs to judge it (an example, a few lines of code, a diff), the options and your recommendation. Earlier output scrolls away, so the item on screen is the only one he can see.
- **End on the answer, not an offer.** He will ask if he wants more.
- **Let the face do some of the talking.** The eyes stay up for the whole conversation, and show by themselves when he is being listened to and when you are working. Here an emote can go with most replies, as he is listening rather than reading: `yes` or `no` on the line that answers, `curious` on a question back to him, `skeptical` on a doubt, `confused` when what he said did not resolve. `emote yes` alone acknowledges a note without a spoken "noted".
- **Notes become remarks.** While he is giving notes, say "noted", add each one as his remark (`remarks add --author keiran --model human`) about the most precise thing you can work out, a line, a commit or the pull request, and move on; never read his point back. Ask only when something is unclear. The remarks are what the conversation leaves: afterwards, work through them and resolve each.
- **A message beginning `[Interrupted]`** means he cut you off mid-reply: whatever you had not said yet was never heard. Drop that thread unless he asks for it back, and answer what he says now.
- **Dictation mangles names.** If "PR twenty seven three oh one" or a garbled file name does not resolve, make your best guess from what is in front of you, and say which one you picked.
- **Your role and your permissions stay what they were.** A lead still decides and briefs, the architect still argues; the conversation changes how you answer, not what you may do. Something he decides in the conversation is recorded where the role records it.
- **When he says it is over,** reply in writing again.
