# A brief for subagents that draw

English | [한국어](subagent-brief.ko.md)

An agent that has just drawn something finds it hard to see what looks wrong, because it already knows what the picture is meant to be. When a drawing needs another attempt, it often helps to hand it to a subagent that hasn't seen the conversation. That subagent knows only what the brief tells it, so please turn impressions into numbers.

## The template

Copy this and fill in the parts in `〈 〉`.

```text
Please draw 〈what〉 with the dotwright skill. Read skills/dotwright/SKILL.md and references/figures.md first.

[One sentence]  What a viewer would say about the picture: 〈an action or a state〉
[Style]         〈proportions, colors, outline and face, one line each〉
[Leave out]     〈what must not appear〉
[Numbers]       〈rows and thickness for height, head, neck, torso, arms and legs〉
[Motion]        〈names and frame counts, and what changes in each frame〉
[Past failures] 〈feedback you have received, word for word〉
[File]          〈the one file to create〉. Please do not change any other file.
[Checks]        Open every frame at 8x and look at it. Count the numbers with code.
[Report]        The path of the enlarged picture, the measured numbers, and the one frame you think is weakest, with the reason
```

- **Past failures** matter the most. Quote the feedback as it was given, such as "the neck is too long", and put a number next to it.
- **Ask for the weakest frame.** A report that says "it went well" doesn't tell you what to fix.
- **Think about how a number could be met and still look wrong.** If a drawing passes the check but feels off, fix the way you measure before you fix the drawing.
- Open the picture yourself before you trust the report.

## When you have a saved style

You don't need to write `[Style]` and `[Numbers]` by hand. This command gathers the numbers measured from your samples and the rules you wrote down, and prints them as a brief. Add `[One sentence]`, `[Past failures]`, `[File]` and `[Report]`, and it is ready to hand over.

```bash
python -m dotwright style little --ask "a baker"
```

[references/style.md](../skills/dotwright/references/style.md) explains how to settle on a style and save it. It is written in Korean.

## A filled-in example: the mannequin

This is the brief behind `works/mannequin.py`, translated from Korean.

```text
Please draw a jet-black mannequin running, seen from the side, with the dotwright skill.
Read skills/dotwright/SKILL.md and references/figures.md first. The default big-headed style does not apply here.

[One sentence]  "The mannequin runs as if nothing were unusual."
[Style]         An adult body, filled with a single black (#15121c). No outline and no shading.
                No exaggeration. The humor comes from a calm body in an odd situation.
[Leave out]     Face, hair, scarf, coat tails, weapons, fingers. Nothing that flutters.
[Numbers]       Based on a standing height of 30 dots.
                Head   4 to 5 rows high, 4 dots wide, round.
                Neck   At most 6 rows from the top of the head to the shoulders (5 for the head, 1 for the neck).
                       The shoulder is the first row wider than 1.4 times the head.
                       The row right below the head must be more than 1 dot narrower than the head. At equal width, head and neck become one post.
                       The chin sits 2 dots ahead of the front of the neck, and the nape slopes into the back.
                Torso  10 to 11 rows from shoulder to crotch. Chest 6 dots, waist 4 dots at its thinnest row.
                Legs   Half the height. Thigh 4 dots, calf 3, ankle 2, foot 4.
                Arms   2 to 3 dots thick. When they hang, the fingertips reach mid-thigh.
                Limbs keep the same length in every frame. Fix any difference larger than 1 dot.
                Fill any hole inside the body smaller than 4 dots.
[Motion]        Run, 8 frames (contact, down, passing, up, twice), jump 1, fall 1,
                stand 2, kick 3 (raise the knee, extend, withdraw), hit 2 (fold and slide back, then stagger and hold).
                In the run, the down frame is the lowest, and passing is as high as up.
                The body leans 10 to 15 degrees forward, elbows are close to a right angle, and the head moves at most 2 dots up or down.
[Past failures] "The original is a mannequin-like silhouette, not an exaggerated character."
                  It had stick limbs with a fluttering scarf and coat tails.
                "The neck is so long that it feels uncanny."
                  It took nine rows from the top of the head to the shoulders. Only rows narrower than the head
                  were being counted, so a standing pose with a neck as thick as the head passed with zero.
[File]          works/mannequin.py only, with POSES (name to frames) and draw().
                You may work out the poses from a skeleton, but the final dots are typed as letters in the file.
                Please do not change any other file.
[Checks]        Open every frame at 8x and look at it. Count the rows from top to shoulder, the head size and the connected dots with code.
                Make a GIF of the run cycle in place as well.
[Report]        The path of the enlarged picture, the measured numbers, and the weakest frame with the reason
```

## What to look at when it comes back

1. **Head and neck.** Count the rows from the top of the head to the shoulders. If this is off, fixing the rest won't make it comfortable to look at.
2. **Accidental shapes.** Check that an arm doesn't read as a spike growing out of the chest, or a foot as a hook.
3. **From frame to frame.** Put each frame next to the standing pose and compare the length of the limbs.
4. **At its real size.** Make sure you can still tell what it is doing without the zoom.

If something needs another pass, tell the same agent which picture and which rows. Add the feedback to "Past failures" in your brief too.
