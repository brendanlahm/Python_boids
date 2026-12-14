# Python boids

Boids are an artificial life model of flocking, published by Craig Reynolds in 1987 as
"Flocks, Herds, and Schools: A Distributed Behavioral Model" (SIGGRAPH '87). The name is
short for "bird-oid object". Each boid is an independent agent that steers by three local
rules:

- **Separation** — steer away from crowding neighbors (`avoid_others`)
- **Alignment** — match the average heading and speed of neighbors (`match_velocity`)
- **Cohesion** — steer toward the average position of neighbors (`fly_towards_center`)

**Boids are a decentralized swarm.** There is no leader, no flock plan, and no global
controller: nothing in the model represents "the flock" at all. Every boid reacts only to
the neighbors inside its own perception radius (`VISUAL_RANGE`), and the flock is an
emergent property of those local interactions rather than something any agent computes.
This is why the flock degrades gracefully — it splits around obstacles and reforms, with
no single point of failure. Real flocks are local in the same way, though not identically:
work on starling murmurations found that a bird interacts with roughly its seven nearest
neighbors regardless of how far away they are, rather than with everything inside a fixed
radius as modeled here.

The same holds for the behaviors added here: fleeing a predator and perching are decided
by each boid from what it can see locally, not coordinated across the flock.

***

## Description
Run the python script to simulate the boids. Tuning constants are at the top of `boids.py`.

The flock size and the number of predators can be set from the command line:

```bash
python3 boids.py --boids 150 --predators 2
```

Predators (red, larger) chase the nearest boid they can see; boids steer away from any
predator within `FLEE_RANGE`. The defaults come from `NUM_BOIDS` and `NUM_PREDATORS`;
pass `--predators 0` for the original predator-free flocking.

Boids that drift down to the bottom of the screen perch: they land on the ground, sit
still for a random spell (`PERCH_TIME_MIN` to `PERCH_TIME_MAX` frames), then take off and
rejoin the flock. A perched boid does not influence the flock while it rests, will not
land on top of another perched boid, and is startled back into the air early if a predator
comes within `FLEE_RANGE`.

## Badges
On some READMEs, you may see small images that convey metadata, such as whether or not all the tests are passing for the project. You can use Shields to add some to your README. Many services also have instructions for adding a badge.

## Visuals
Depending on what you are making, it can be a good idea to include screenshots or even a video (you'll frequently see GIFs rather than actual videos). Tools like ttygif can help, but check out Asciinema for a more sophisticated method.

## Installation
Within a particular ecosystem, there may be a common way of installing things, such as using Yarn, NuGet, or Homebrew. However, consider the possibility that whoever is reading your README is a novice and would like more guidance. Listing specific steps helps remove ambiguity and gets people to using your project as quickly as possible. If it only runs in a specific context like a particular programming language version or operating system or has dependencies that have to be installed manually, also add a Requirements subsection.

## Usage
Use examples liberally, and show the expected output if you can. It's helpful to have inline the smallest example of usage that you can demonstrate, while providing links to more sophisticated examples if they are too long to reasonably include in the README.

## Support
Tell people where they can go to for help. It can be any combination of an issue tracker, a chat room, an email address, etc.

## Roadmap
If you have ideas for releases in the future, it is a good idea to list them in the README.

## Contributing
State if you are open to contributions and what your requirements are for accepting them.

For people who want to make changes to your project, it's helpful to have some documentation on how to get started. Perhaps there is a script that they should run or some environment variables that they need to set. Make these steps explicit. These instructions could also be useful to your future self.

You can also document commands to lint the code or run tests. These steps help to ensure high code quality and reduce the likelihood that the changes inadvertently break something. Having instructions for running tests is especially helpful if it requires external setup, such as starting a Selenium server for testing in a browser.

## Authors and acknowledgment
Show your appreciation to those who have contributed to the project.

## License
For open source projects, say how it is licensed.

## Project status
If you have run out of energy or time for your project, put a note at the top of the README saying that development has slowed down or stopped completely. Someone may choose to fork your project or volunteer to step in as a maintainer or owner, allowing your project to keep going. You can also make an explicit request for maintainers.
