# dotwright

English | [한국어](README.ko.md)

**A pixel art engine and agent skill. No image model, local model or reference images needed.**

Welcome, and thank you for stopping by. With dotwright, you describe a picture in your own words, and your coding agent draws it for you, one dot at a time.

![An angler nodding off at the end of a pier at sunset](gallery/pier.anim.png)

> **The prompt for this picture**
> "At sunset, an angler nods off at the end of a pier, just as the float starts to move. Make it a seamless 4-second loop, 240 by 160 pixels."

The original prompt was in Korean, and the picture was refined over a few rounds of feedback.

## What it is

dotwright comes in two parts that work together.

- **The engine** is written in Python and NumPy. It takes care of camera views, light, shadow, reflections, weather, animation and export.
- **The skill** guides your agent through each drawing: how to simplify a subject, pose a figure, place a light and check the result.

| What you need | What you don't need |
|---|---|
| A coding agent that supports skills, such as Claude Code | An image model or its API key |
| Python 3.12 or later, and NumPy | A GPU or a local model |
| ffmpeg, only for JPEG, GIF and video | Reference images |

If you do have a photo, a sketch or a screenshot, you are welcome to use it. It just isn't required.

## What it can do

Here are the main features, each with a prompt you can try. There is no special syntax to learn, so please feel free to use your own words.

| Feature | Example prompt |
|---|---|
| **Characters, animals and objects** | "Draw a grandma blowing on a fish-shaped bun as big as her face." |
| **One style for every character**, saved and checked | "This is the style I want. Save it, then draw a baker and a blacksmith the same way." |
| **Sprite sheets** in four or eight directions, with idle and walk cycles | "Make a four-direction sprite sheet of a little witch, with idle and walk." |
| **Animated loops** that tell a small story | "Draw an old man on a park bench who wraps his scarf around a snowman, then sneezes. Make it a 5-second loop." |
| **Light and shadow** from windows, lamps, fire and the moon | "Draw a reading corner at night, lit by one small lamp." |
| **Day to night** in a single loop, with reflections on water | "Draw a seaside village and let one day pass, from morning to night." |
| **Weather and effects**: snow, rain, petals, embers and smoke | "Draw a food stall in a snowy alley at night, with snow falling slowly." |
| **Particle effects**, sword trails and wind, as frames for your game | "Make a small explosion with smoke, and a sword trail for a three-hit combo." |
| **Layout drafts** before the real drawing | "Before you draw my potion shop, please show me three layouts." |
| **Your own sketch or photo** as a starting point | "Here is my doodle of a snail. Please turn it into pixel art and keep my proportions." |
| **Your game's style**, read from a screenshot | "Here is a screenshot of my game. Please draw a shopkeeper who fits in." |
| **Timing** from a video or GIF | "Here is a short clip. Please give my slime the same bounce." |
| **Game UI**: dialogue boxes, hearts, inventory and buttons | "Make an inventory window with eight slots and a red START button." |
| **Sound effects and short tunes**, made in code | "Make a coin sound and soft footsteps for my game." |
| **Export** to PNG, APNG, GIF, MP4, sprite sheets and parallax layers with JSON | "Export this background as separate layers for my game engine." |

The skill also looks over its own work before handing it to you. It checks for stray pixels, disconnected necks, jumpy frames, loops that don't close and snowflakes that cover a face.

## Keep one style for every character

A game needs more than one good character. It needs all of them to look like they belong together, even when you draw the tenth one a month later. Once you settle on a style, dotwright saves it in your project and uses it for every character you ask for.

![Five people drawn in three saved styles](gallery/styles@5x.png)

*Each row is one saved style. The first two people in each row, and the firefighter in the top row, set the style. The others were drawn from the saved style guide and then lightly touched up.*

1. **Describe a style, or show a picture.**
   > **Prompt:** "I'd like tall, slim adults in flat colors, with no outline and no face. Please draw two people first."
2. **Look at the samples, and save the style when you like it.**
   > **Prompt:** "I like these. Save this style as *tall*."
3. **Ask for anyone.**
   > **Prompt:** "Draw a firefighter, a cook and a grandma in the *tall* style."

dotwright measures your samples: proportions, outline, eyes, colors and level of detail. It also keeps the rules that numbers can't show, such as which way everyone faces. Each new character is checked against them and placed next to the samples, so you can see right away if someone stands out.

Three styles are included: `little` (the default), `tall` and `pocket`. Yours are saved in a `styles` folder, so you can share them with your team like any other file.

## What you can make

Here are some game scenes, grouped by camera view. Every picture was drawn with dotwright, and some were refined over a few rounds of feedback. The prompt under each one is a starting point for a similar scene, so yours will have its own look.

### Side view: platformers, side-scrollers, cozy sims

| ![Forest trail](gallery/forest_road@2x.png) | ![Crystal cave](gallery/crystal_cave@2x.png) |
|---|---|
| **Prompt:** "Draw a side-scrolling forest trail with rolling ground, lanterns and hills in the distance. Make it loop." | **Prompt:** "Draw a side view of a cave lit by blue crystals, with an old mine cart under a lantern." |

### Top-down: RPGs, farming, adventure

| ![Cabin by a stream](gallery/stream_home.anim.png) | ![Lighthouse cliff](gallery/lighthouse@3x.png) |
|---|---|
| **Prompt:** "Draw a top-down map with a log cabin just across a small stream." | **Prompt:** "Draw a top-down sea cliff where a mail carrier climbs up to a lighthouse to deliver one letter." |

### Isometric: shops, builders, tactics

| ![Bakery at four in the morning](gallery/bakery@3x.png) | ![Rooftop home](gallery/rooftop.anim.png) |
|---|---|
| **Prompt:** "Draw an isometric bakery at four in the morning, the only place awake in town." | **Prompt:** "Draw an isometric rooftop home with one small room and laundry for the whole family." |

### Perspective: visual novels, point-and-click

| ![Sunny room](gallery/sunny_room.png) | ![Canal teahouse](gallery/canal.anim.png) |
|---|---|
| **Prompt:** "Draw a quiet room in perspective, where the cat has already claimed the sunny spot." | **Prompt:** "Draw a teahouse by a canal, with a boatman waiting under the bridge. Loop from morning to night." |

### Characters and UI

| ![Firefighter sprite sheet](gallery/firefighter.cast.anim.png) | ![Dialogue, hearts and bag](gallery/window.png) |
|---|---|
| **Prompt:** "Make a four-direction sprite sheet of a rookie firefighter whose helmet is far too big." | **Prompt:** "Make a dialogue box for a hungry boar, with hearts, coins and a bag." |

### Particle effects

![Eight particle effects](gallery/particles.anim.png)

**Prompt:** "Make particle effects for my game: a sword hit, an explosion, a splash, a level-up, a campfire, a magic orb, falling leaves and a treasure chest."

![Eight trail and wind effects](gallery/trails.anim.png)

**Prompt:** "Add trails to my game: a three-hit sword combo, a spin attack, a dash with afterimages, a homing magic shot, a falling star, a spring breeze, a whirlwind and claw marks."

## Demo games

These three small games show the art at work, each from a different camera view. Every picture, sound and tune in them was made with dotwright. You can [play them in your browser](https://zaffre001.github.io/dotwright/). They can be played in English or Korean, with a keyboard, a mouse or touch.

| ![Clocking Out](gallery/clocking_out.anim.png) | ![No Address](gallery/mail.anim.png) | ![Sheep Do Not Listen](gallery/sheep.anim.png) |
|---|---|---|
| **[Clocking Out](https://zaffre001.github.io/dotwright/clocking_out.html)**<br>Side view. The store has closed, and a mannequin runs home along the walls. One button is all you need. | **[No Address](https://zaffre001.github.io/dotwright/mail.html)**<br>Top-down. A new mail carrier has letters that only say things like "To the one who is always wet." | **[Sheep Do Not Listen](https://zaffre001.github.io/dotwright/sheep.html)**<br>Isometric. A small puzzle about sheep who have their own plans. |

*Clocking Out* is an unofficial fan homage to **Nom 2 (놈투)**, the one-button mobile game that Gamevil released in 2005. It was made out of affection for a game that is hard to find today. All rights to the original game, its name and its characters belong to their owner, Com2uS Holdings (formerly Gamevil). This project is not affiliated with or endorsed by the company, and it does not include any art, music, levels or code from the original.

The demo games run on a small script written for this repository. For your own game, dotwright prepares the art and your game engine takes it from there.

## Why I made it

I made dotwright for indie developers and for everyone who loves pixel art.

Even a small game needs a lot of art, and all of it has to feel like one world. Image models can capture the mood of pixel art, but the dots often drift off the grid, and the same character can look different from one frame to the next. dotwright draws in code instead. Every dot stays on the grid, your character stays the same from pose to pose, and you can open the file and change a single dot whenever you like.

Good pixel art also depends on what you leave out. That is why the skill asks your agent to choose first and draw second. I hope it helps your game look the way you imagined it.

## Getting started

```bash
npx skills add zaffre001/dotwright -g -y
python -m pip install "numpy>=2.5,<3"
```

The first line installs the skill for Claude Code and for other agents that read `~/.agents/skills`. It needs Node.js 22.20 or later, and the drawing itself runs on Python 3.12 or later. If pip refuses because your system manages Python, ask your agent to set up a virtual environment.

If you'd also like the finished examples in `works/`, clone the repository and link it instead.

```bash
git clone https://github.com/zaffre001/dotwright.git
python -m pip install -r dotwright/skills/dotwright/requirements.txt
mkdir -p ~/.claude/skills && ln -s "$PWD/dotwright/skills/dotwright" ~/.claude/skills/dotwright
```

Once it is installed, just ask your agent:

> **Prompt**
> "Draw two people sharing an umbrella at a rainy bus stop, in pixel art."

A few things to know before you start:

- The guides, code comments and command output are written in Korean.
- The built-in pixel font covers Korean, digits and capital English letters.
- There is no physics engine. The demo games use simple rules of their own.
- If you'd like to hand a drawing to a subagent, there is a [brief you can copy](docs/subagent-brief.md).

If something doesn't work as you expect, please open an issue. Feedback is always welcome.

## License

dotwright is released under the [MIT License](LICENSE). You are free to use, change and sell what you make with it, including in commercial games. If you share the code itself, please keep the license notice with it.

The MIT License covers this repository only. It does not grant any rights to *Nom 2*, which belong to Com2uS Holdings.
