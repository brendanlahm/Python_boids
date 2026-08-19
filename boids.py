"""Boids flocking simulation. Run this file to start the animation."""

import argparse
import math
import random
import sys

import pygame

NUM_BOIDS = 100
VISUAL_RANGE = 75
MARGIN = 200
TURN_FACTOR = 1
CENTERING_FACTOR = 0.005
MIN_DISTANCE = 20
AVOID_FACTOR = 0.1 # Increased
MATCHING_FACTOR = 0.05
SPEED_LIMIT = 20 # Increased
DRAW_TRAIL = False
HISTORY_LENGTH = 50
BACKGROUND_COLOR = (40, 44, 52)
BOID_COLOR = (85, 140, 244)
BOID_SIZE = 15

NUM_PREDATORS = 1
PREDATOR_COLOR = (232, 90, 82)
PREDATOR_SIZE = 26
PREDATOR_VISUAL_RANGE = 200
PREDATOR_SPEED_LIMIT = 22
PREDATOR_TURN_FACTOR = 3 # Stronger than the flock's, to match the higher speed
CHASE_FACTOR = 0.02
FLEE_RANGE = 150
FLEE_FACTOR = 4

GROUND_MARGIN = 20 # How close to the bottom edge counts as the ground
GROUND_APPROACH_MARGIN = 80 # Gentle lift above the ground, so only stragglers land
PERCH_TIME_MIN = 90 # Frames spent resting, i.e. 1.5s at 60fps
PERCH_TIME_MAX = 420
TAKEOFF_SPEED = 8


class Boid:
    def __init__(self, width, height):
        self.x = random.random() * width
        self.y = random.random() * height
        self.dx = random.random() * 10 - 5
        self.dy = random.random() * 10 - 5
        self.history = []
        self.perch_timer = 0

    @property
    def perched(self):
        return self.perch_timer > 0


class Predator(Boid):
    """A boid that hunts the flock instead of joining it."""


def distance(boid1, boid2):
    return math.sqrt((boid1.x - boid2.x) ** 2 + (boid1.y - boid2.y) ** 2)


def keep_within_bounds(boid, width, height, turn_factor=TURN_FACTOR,
                       bottom_margin=MARGIN):
    if boid.x < MARGIN:
        boid.dx += turn_factor
    if boid.x > width - MARGIN:
        boid.dx -= turn_factor
    if boid.y < MARGIN:
        boid.dy += turn_factor
    if bottom_margin and boid.y > height - bottom_margin:
        boid.dy -= turn_factor


def fly_towards_center(boid, boids):
    center_x = 0
    center_y = 0
    num_neighbors = 0

    for other_boid in boids:
        if distance(boid, other_boid) < VISUAL_RANGE:
            center_x += other_boid.x
            center_y += other_boid.y
            num_neighbors += 1

    if num_neighbors:
        center_x /= num_neighbors
        center_y /= num_neighbors

        boid.dx += (center_x - boid.x) * CENTERING_FACTOR
        boid.dy += (center_y - boid.y) * CENTERING_FACTOR


def avoid_others(boid, boids):
    move_x = 0
    move_y = 0
    for other_boid in boids:
        if other_boid is not boid:
            if distance(boid, other_boid) < MIN_DISTANCE:
                move_x += boid.x - other_boid.x
                move_y += boid.y - other_boid.y

    boid.dx += move_x * AVOID_FACTOR
    boid.dy += move_y * AVOID_FACTOR


def match_velocity(boid, boids):
    avg_dx = 0
    avg_dy = 0
    num_neighbors = 0

    for other_boid in boids:
        if distance(boid, other_boid) < VISUAL_RANGE:
            avg_dx += other_boid.dx
            avg_dy += other_boid.dy
            num_neighbors += 1

    if num_neighbors:
        avg_dx /= num_neighbors
        avg_dy /= num_neighbors

        boid.dx += (avg_dx - boid.dx) * MATCHING_FACTOR
        boid.dy += (avg_dy - boid.dy) * MATCHING_FACTOR


def avoid_predators(boid, predators):
    move_x = 0
    move_y = 0
    for predator in predators:
        gap = distance(boid, predator)
        if 0 < gap < FLEE_RANGE:
            # Unit vector away from the predator, weighted by how close it is.
            weight = (FLEE_RANGE - gap) / FLEE_RANGE
            move_x += (boid.x - predator.x) / gap * weight
            move_y += (boid.y - predator.y) / gap * weight

    boid.dx += move_x * FLEE_FACTOR
    boid.dy += move_y * FLEE_FACTOR


def start_perching(boid):
    """Settle a boid that has touched down for a random rest."""
    boid.dy = 0
    # dx is left alone: the boid does not move while perched, but drawing uses
    # it, so the bird keeps facing the way it came in.
    boid.perch_timer = random.randint(PERCH_TIME_MIN, PERCH_TIME_MAX)


def has_room_to_land(boid, boids):
    """Boids will not land on top of a bird that is already perched."""
    for other in boids:
        if other is not boid and other.perched:
            if distance(boid, other) < MIN_DISTANCE:
                return False
    return True


def take_off(boid):
    boid.perch_timer = 0
    boid.dy = -TAKEOFF_SPEED


def rest_on_ground(boid, predators):
    """Count down a perched boid's rest, cutting it short if a predator nears."""
    boid.perch_timer -= 1
    startled = any(distance(boid, predator) < FLEE_RANGE for predator in predators)
    if startled or not boid.perched:
        take_off(boid)


def chase_boids(predator, boids):
    """Steer the predator towards the closest boid it can see."""
    target = None
    target_distance = PREDATOR_VISUAL_RANGE

    for boid in boids:
        gap = distance(predator, boid)
        if gap < target_distance:
            target = boid
            target_distance = gap

    if target is not None:
        predator.dx += (target.x - predator.x) * CHASE_FACTOR
        predator.dy += (target.y - predator.y) * CHASE_FACTOR


def limit_speed(boid, speed_limit=SPEED_LIMIT):
    speed = math.sqrt(boid.dx * boid.dx + boid.dy * boid.dy)
    if speed > speed_limit:
        boid.dx = (boid.dx / speed) * speed_limit
        boid.dy = (boid.dy / speed) * speed_limit


def draw_boid(surface, boid, color=BOID_COLOR, size=BOID_SIZE):
    angle = math.atan2(boid.dy, boid.dx)
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)

    # Triangle points relative to the boid, rotated by its heading.
    local_points = [(0, 0), (-size, size / 3), (-size, -size / 3)]
    points = []
    for lx, ly in local_points:
        rx = lx * cos_a - ly * sin_a
        ry = lx * sin_a + ly * cos_a
        points.append((boid.x + rx, boid.y + ry))

    pygame.draw.polygon(surface, color, points)

    if DRAW_TRAIL and boid.history:
        pygame.draw.lines(surface, color, False, boid.history)


def update(boids, predators, width, height):
    """Advance the simulation by one frame."""
    ground = height - GROUND_MARGIN
    # Perched boids are landmarks, not flockmates: they steer nobody.
    flying = [boid for boid in boids if not boid.perched]

    for boid in boids:
        if boid.perched:
            boid.y = ground # The window may have been resized under it
            rest_on_ground(boid, predators)
            if boid.perched:
                continue

        fly_towards_center(boid, flying)
        avoid_others(boid, boids)
        match_velocity(boid, flying)
        avoid_predators(boid, predators)
        limit_speed(boid)
        # A softer bound than the other edges, so boids that drop low can still
        # reach the ground and perch instead of always being turned away.
        keep_within_bounds(boid, width, height,
                           bottom_margin=GROUND_APPROACH_MARGIN)

        boid.x += boid.dx
        boid.y += boid.dy

        if boid.y >= ground and boid.dy > 0:
            boid.y = ground
            if has_room_to_land(boid, boids):
                start_perching(boid)
            else:
                take_off(boid) # The spot is taken, so come round again

        boid.history.append((boid.x, boid.y))
        boid.history = boid.history[-HISTORY_LENGTH:]

    for predator in predators:
        chase_boids(predator, boids)
        avoid_others(predator, predators)
        limit_speed(predator, PREDATOR_SPEED_LIMIT)
        keep_within_bounds(predator, width, height, PREDATOR_TURN_FACTOR)

        predator.x += predator.dx
        predator.y += predator.dy
        predator.history.append((predator.x, predator.y))
        predator.history = predator.history[-HISTORY_LENGTH:]


def draw_scene(surface, boids, predators):
    surface.fill(BACKGROUND_COLOR)
    for boid in boids:
        draw_boid(surface, boid)
    for predator in predators:
        draw_boid(surface, predator, PREDATOR_COLOR, PREDATOR_SIZE)
    pygame.display.flip()


def init_boids(width, height, num_boids=NUM_BOIDS):
    return [Boid(width, height) for _ in range(num_boids)]


def init_predators(width, height, num_predators=NUM_PREDATORS):
    return [Predator(width, height) for _ in range(num_predators)]


def non_negative_int(value):
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError(f"must be 0 or greater, got {value}")
    return number


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "-p",
        "--predators",
        type=non_negative_int,
        default=NUM_PREDATORS,
        metavar="N",
        help="number of predators that hunt the flock (default: %(default)s)",
    )
    parser.add_argument(
        "-b",
        "--boids",
        type=non_negative_int,
        default=NUM_BOIDS,
        metavar="N",
        help="number of boids in the flock (default: %(default)s)",
    )
    return parser.parse_args(argv)


def main():
    args = parse_args()

    pygame.init()
    pygame.display.set_caption("Boids")

    info = pygame.display.Info()
    width, height = info.current_w, info.current_h
    screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)

    boids = init_boids(width, height, args.boids)
    predators = init_predators(width, height, args.predators)
    clock = pygame.time.Clock()

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            elif event.type == pygame.VIDEORESIZE:
                width, height = event.w, event.h
                screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)

        update(boids, predators, width, height)
        draw_scene(screen, boids, predators)

        clock.tick(60)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
