"""Boids flocking simulation. Run this file to start the animation."""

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


class Boid:
    def __init__(self, width, height):
        self.x = random.random() * width
        self.y = random.random() * height
        self.dx = random.random() * 10 - 5
        self.dy = random.random() * 10 - 5
        self.history = []


def distance(boid1, boid2):
    return math.sqrt((boid1.x - boid2.x) ** 2 + (boid1.y - boid2.y) ** 2)


def keep_within_bounds(boid, width, height):
    if boid.x < MARGIN:
        boid.dx += TURN_FACTOR
    if boid.x > width - MARGIN:
        boid.dx -= TURN_FACTOR
    if boid.y < MARGIN:
        boid.dy += TURN_FACTOR
    if boid.y > height - MARGIN:
        boid.dy -= TURN_FACTOR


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


def limit_speed(boid):
    speed = math.sqrt(boid.dx * boid.dx + boid.dy * boid.dy)
    if speed > SPEED_LIMIT:
        boid.dx = (boid.dx / speed) * SPEED_LIMIT
        boid.dy = (boid.dy / speed) * SPEED_LIMIT


def draw_boid(surface, boid):
    angle = math.atan2(boid.dy, boid.dx)
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)

    # Triangle points relative to the boid, rotated by its heading.
    local_points = [(0, 0), (-15, 5), (-15, -5)]
    points = []
    for lx, ly in local_points:
        rx = lx * cos_a - ly * sin_a
        ry = lx * sin_a + ly * cos_a
        points.append((boid.x + rx, boid.y + ry))

    pygame.draw.polygon(surface, BOID_COLOR, points)

    if DRAW_TRAIL and boid.history:
        pygame.draw.lines(surface, BOID_COLOR, False, boid.history)


def init_boids(width, height):
    return [Boid(width, height) for _ in range(NUM_BOIDS)]


def main():
    pygame.init()
    pygame.display.set_caption("Boids")

    info = pygame.display.Info()
    width, height = info.current_w, info.current_h
    screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)

    boids = init_boids(width, height)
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

        for boid in boids:
            fly_towards_center(boid, boids)
            avoid_others(boid, boids)
            match_velocity(boid, boids)
            limit_speed(boid)
            keep_within_bounds(boid, width, height)

            boid.x += boid.dx
            boid.y += boid.dy
            boid.history.append((boid.x, boid.y))
            boid.history = boid.history[-HISTORY_LENGTH:]

        screen.fill(BACKGROUND_COLOR)
        for boid in boids:
            draw_boid(screen, boid)
        pygame.display.flip()

        clock.tick(60)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
