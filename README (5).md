# Maze agents

A Tkinter application that runs four simple AI agents through the same maze and shows them moving step by step, with the number of steps and the total cost of the path each one takes.

The agents:

- random - picks a neighbour at random, preferring cells it has not visited so it does not oscillate
- simple reflex - follows a fixed order of moves and does no planning
- goal-based - breadth-first search, so it takes the path with the fewest steps and ignores tile cost
- utility-based - scores each neighbour by its distance to the goal and the cost of the tile, and picks the best score

The maze has floor tiles, cheap tiles, expensive tiles and walls. The shortest path runs through expensive tiles while a longer route is cheaper, so the goal-based and utility-based agents visibly disagree, which is the point of the comparison.

Written for an Artificial Intelligence course.

## Files

- `maze_agents.py` - the first version. Draws the maze on a canvas with a legend, a speed slider and run/stop/reset buttons. The reflex agent has a small A* lookahead so it avoids obviously bad moves.
- `maze_agents_v2.py` - the rewritten version with a larger interface, a scrolling maze view and a stats panel. Same four agent types; the utility agent adds a revisit penalty and a little random exploration.
- `Maze-Report-full.docx` - the full report: executive summary, a plain-language introduction, design decisions, how to use the app, what to measure, implementation notes and a conclusion.
- `Maze-Report.docx` - a shorter draft of the same report in a simpler style. Its title page still has the `[Your Name]` and `[Date]` placeholders.

## Requirements

Python 3 with Tkinter. The standard library is enough; nothing to install.

## Running

```
python maze_agents_v2.py
```

Choose an agent and press Run; use Stop and Reset between runs, and the speed slider to slow the animation down.
