import unittest

from cursor_cat import (
    AnimationController,
    CatSkin,
    CatState,
    Direction,
    MouseEvent,
    PLAYGROUND_STATES,
    SPRITE_SHEET,
    SpriteAnimator,
    cat_palette,
)


class AnimationControllerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.controller = AnimationController()
        self.controller.observe_pointer(0, 0, 1.0)
        self.controller.last_update_at = 1.0

    def test_click_has_priority_over_motion(self) -> None:
        self.controller.observe_pointer(80, 0, 1.05)
        self.controller.feed(MouseEvent("left_down", 1.05))
        self.assertEqual(self.controller.state(1.06), CatState.CLICK)

    def test_drag_has_priority_over_click(self) -> None:
        self.controller.feed(MouseEvent("left_down", 1.05))
        self.controller.observe_pointer(30, 0, 1.10)
        self.assertEqual(self.controller.state(1.11), CatState.DRAG)

    def test_scroll_has_priority_over_motion(self) -> None:
        self.controller.observe_pointer(70, 0, 1.05)
        self.controller.feed(MouseEvent("scroll", 1.06, -120))
        self.assertEqual(self.controller.state(1.07), CatState.SCROLL)
        self.assertEqual(self.controller.scroll_direction, -1)

    def test_fast_pointer_is_run_then_idle(self) -> None:
        self.controller.observe_pointer(120, 0, 1.05)
        self.assertEqual(self.controller.state(1.06), CatState.RUN)
        self.controller.advance(2.0)
        self.assertEqual(self.controller.state(2.0), CatState.IDLE)

    def test_distance_drives_catch_up_and_rest_states(self) -> None:
        self.assertEqual(self.controller.state(1.1, 251), CatState.RUN)
        self.assertEqual(self.controller.state(1.1, 41), CatState.WALK)
        self.assertEqual(self.controller.state(1.1, 40), CatState.IDLE)
        self.controller.last_movement_at = 0.0
        self.assertEqual(self.controller.state(10.1, 20), CatState.SIT)
        self.assertEqual(self.controller.state(15.1, 20), CatState.LIE_DOWN)
        self.assertEqual(self.controller.state(24.1, 20), CatState.SLEEP)

    def test_direction_quantizes_all_eight_headings(self) -> None:
        self.assertEqual(Direction.from_motion(10, 0, Direction.NORTH), Direction.EAST)
        self.assertEqual(Direction.from_motion(10, 10, Direction.NORTH), Direction.SOUTH_EAST)
        self.assertEqual(Direction.from_motion(0, 10, Direction.NORTH), Direction.SOUTH)
        self.assertEqual(Direction.from_motion(-10, 10, Direction.NORTH), Direction.SOUTH_WEST)
        self.assertEqual(Direction.from_motion(-10, 0, Direction.NORTH), Direction.WEST)
        self.assertEqual(Direction.from_motion(-10, -10, Direction.SOUTH), Direction.NORTH_WEST)
        self.assertEqual(Direction.from_motion(0, -10, Direction.SOUTH), Direction.NORTH)
        self.assertEqual(Direction.from_motion(10, -10, Direction.SOUTH), Direction.NORTH_EAST)

    def test_vertical_and_diagonal_motion_keeps_the_cat_upright(self) -> None:
        self.assertEqual(Direction.NORTH_EAST.upright_facing(Direction.WEST), Direction.EAST)
        self.assertEqual(Direction.SOUTH_EAST.upright_facing(Direction.WEST), Direction.EAST)
        self.assertEqual(Direction.NORTH_WEST.upright_facing(Direction.EAST), Direction.WEST)
        self.assertEqual(Direction.SOUTH_WEST.upright_facing(Direction.EAST), Direction.WEST)
        self.assertEqual(Direction.NORTH.upright_facing(Direction.WEST), Direction.WEST)
        self.assertEqual(Direction.SOUTH.upright_facing(Direction.EAST), Direction.EAST)

    def test_sprite_restarts_when_action_changes(self) -> None:
        sprites = SpriteAnimator()
        sprites.advance(CatState.WALK, 0.0)
        sprites.advance(CatState.WALK, 0.21)
        self.assertGreater(sprites.frame_index, 0)
        sprites.advance(CatState.CLICK, 0.01)
        self.assertEqual(sprites.frame_index, 0)

    def test_sprite_interpolates_leg_pose_between_keyframes(self) -> None:
        sprites = SpriteAnimator()
        sprites.advance(CatState.WALK, 0.0)
        halfway = sprites.advance(CatState.WALK, 0.05)
        self.assertEqual(halfway.paw_a, -5.0)

    def test_cat_skins_have_distinct_complete_palettes(self) -> None:
        black = cat_palette(CatSkin.BLACK)
        orange = cat_palette(CatSkin.ORANGE)
        self.assertNotEqual(black.body, orange.body)
        self.assertNotEqual(black.tail, orange.tail)
        self.assertTrue(orange.label.startswith("Orange"))
        self.assertFalse(black.has_stripes)
        self.assertTrue(orange.has_stripes)
        self.assertNotEqual(black.body, black.outline)
        self.assertNotEqual(black.whisker, black.body)

    def test_playground_exposes_all_sixteen_authored_states(self) -> None:
        self.assertEqual(len(PLAYGROUND_STATES), 16)
        self.assertEqual(set(PLAYGROUND_STATES), set(SPRITE_SHEET) - {CatState.CLICK, CatState.SCROLL, CatState.DRAG})


if __name__ == "__main__":
    unittest.main()
