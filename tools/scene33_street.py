"""Build the connected landward part of 33 without touching any previous scene."""
from scene33_street_parts import rng, trees, contacts
import scene33_street_maps as maps
import scene33_street_blocks as blocks
import scene33_street_lanes as lanes


def build():
    rng.seed(566965)
    trees.clear()
    contacts.clear()
    maps.build()
    blocks.first_street()
    blocks.restaurant_island()
    blocks.outfit_corner()
    blocks.coast()
    blocks.south()
    lanes.hardware()
    lanes.ground()
