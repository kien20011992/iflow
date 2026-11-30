# The page, and keeping the lesson

## Where the page goes

Build the teaching page with `artifact.create_web_static` when its content is fixed at build and saves nothing a visitor enters. Give the user the artifact card in chat with at most two sentences and never retell the page in chat. Publishing sends the excerpts on the page off this machine only when the user shares it. When the user has said the code is confidential, write one self-contained HTML file under `~/workspace/your_files/` instead, with no network requests and readable in light and dark, and give its full path. Use `widget.create_html_widget` only for a small in-chat diagram that needs no saved state.

## What the page must carry

- At the top, the target worded as in chat and the one or two sentence answer.
- The picture that earned the page. A flow uses one column per actor (the person, the screen, the server, the database, an outside service), steps top to bottom in the order they happen, each branch labelled with its condition. A comparison shows before and after side by side with the difference marked. A chart carries one sentence beside it saying what the numbers mean in practice.
- Each step opens to its plain explanation, the real code copied verbatim with file and line, the reason with its source and the real output where it was run.
- The example from chat, with the same names and values.
- A short glossary of the terms of art the page uses.

One name per thing, the same on the page and in chat. The page asks no questions. Questions stay in chat.

## Keeping the lesson

Only when the user asks to keep it. The file is `docs/iflow/<task-slug>/how/<topic-slug>.md`, with `docs/` at the git root or under `~/workspace` outside git. `<task-slug>` is the task directory the user names by id, name or path. When they name none, use a new `<topic-slug>-<id>` with `<id>` four hex characters from `openssl rand -hex 2`. Never use an existing directory picked by guessing that it is the same task. Write it in the user language for a reader who has not seen the chat:

1. What the code does and why: the answer, the parts in the order they run, the example and each reason with its source. A flow goes in as a Mermaid block, which GitHub and most editors draw.
2. What is still open: points not settled, reasons only inferred and claims only read and not run.
3. Sources: commits, files, plans and notes the lesson rests on.

A second lesson on the same topic updates that file rather than starting another. Say the file full path when it is written.
