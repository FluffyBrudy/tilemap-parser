from __future__ import annotations

import warnings
from collections.abc import Iterable, Iterator
from math import floor, isfinite
from typing import Any

from ..hitbox import HitboxState
from ..protocols import ICollidableView
from ...utils.geometry import get_shape_aabb
from .hit import CollisionHit, _check_collision_dyn
from .shapes import _combined_aabb, _get_shapes


class _HitboxFixture:
    """Internal live view of an attached hitbox state as a collidable.

    Read-only by design: x/y delegate to the owner; shapes and layer/mask
    are read from the state on every query, so ``HitboxState.sync()`` needs
    no manager notification. Not public API: games attach states, the
    manager materializes fixtures per query."""

    __slots__ = ("state",)

    def __init__(self, state: HitboxState) -> None:
        self.state = state

    @property
    def x(self) -> float:
        return self.state.owner.x

    @property
    def y(self) -> float:
        return self.state.owner.y

    @property
    def collision_shapes(self) -> list:
        return self.state.collision_shapes

    @property
    def collision_shape(self) -> Any:
        shapes = self.state.collision_shapes
        return shapes[0] if shapes else None

    @property
    def collision_layer(self) -> int:
        return self.state.collision_layer

    @property
    def collision_mask(self) -> int:
        return self.state.collision_mask


class ObjectCollisionManager:
    """
    Uniform grid rebuilt per all-vs-all query; linear scan for single.

    Owners may attach hitbox states (``add_object(owner, hitbox_state=state)``
    or ``attach_hitboxes``): each attached state becomes an extra broadphase
    entry next to the owner's body, so lifecycle is automatic (no ghost
    entries after ``remove_object``) and an idle state (no active window)
    contributes nothing.
    """

    def __init__(
        self,
        objects: Iterable[ICollidableView] | None = None,
        *,
        cell_size: float = 128.0,
    ) -> None:
        if not isfinite(cell_size) or cell_size <= 0:
            raise ValueError("cell_size must be a finite positive number")

        self.objects: list[ICollidableView] = []
        self._hitbox_states: list[HitboxState] = []
        self._hitbox_windows: dict[int, tuple[str | None, int | None, int]] = {}
        self._hitbox_targets: dict[int, set[int]] = {}
        self.cell_size = float(cell_size)
        if objects is not None:
            for obj in objects:
                self.add_object(obj)

    def __len__(self) -> int:
        """Return the number of objects currently managed."""
        return len(self.objects)

    def __iter__(self) -> Iterator[ICollidableView]:
        """Iterate over managed objects in insertion order."""
        return iter(self.objects)

    def __contains__(self, obj: object) -> bool:
        """Return True if the exact object instance is managed."""
        return any(existing is obj for existing in self.objects)

    def _find_object_index(self, obj: ICollidableView) -> int:
        for index, existing in enumerate(self.objects):
            if existing is obj:
                return index
        return -1

    def add_object(
        self,
        obj: ICollidableView,
        *,
        allow_shapeless: bool = False,
        hitbox_state: HitboxState | None = None,
    ) -> None:
        """Register an object, optionally attaching one hitbox state.

        ``add_object(owner, hitbox_state=state)`` is the atomic form of
        ``add_object(owner)`` followed by ``attach_hitboxes(owner, state)``:
        the insertion order is enforced here instead of by the caller.

        Refuses shapeless objects with a warning; gate on has_collision.
        ``allow_shapeless=True`` opts in for objects whose shape set changes
        dynamically: shapeless objects are silently inert in grid queries
        (no cells, no pairs). A supplied ``hitbox_state`` also keeps a
        shapeless owner valid: its attached state is the collision surface."""
        if hitbox_state is not None:
            self._validate_hitbox_attachment(obj, hitbox_state)
        if self._find_object_index(obj) != -1:
            warnings.warn(
                f"Object {obj} is already in the collision manager, skipping.",
                UserWarning,
                stacklevel=2,
            )
            return
        if not _get_shapes(obj) and not allow_shapeless and hitbox_state is None:
            warnings.warn(
                f"Object {obj} has no collision shapes, not added: "
                f"gate on has_collision before adding (render-only objects "
                f"do not belong in the manager).",
                UserWarning,
                stacklevel=2,
            )
            return
        self.objects.append(obj)
        if hitbox_state is not None:
            self._hitbox_states.append(hitbox_state)

    def _validate_hitbox_attachment(
        self, owner: ICollidableView, state: HitboxState
    ) -> None:
        if getattr(state, "owner", None) is not owner:
            raise ValueError(
                f"Hitbox state owner does not match attach target {owner}."
            )
        if any(existing is state for existing in self._hitbox_states):
            raise ValueError(f"Hitbox state is already attached to {owner}.")

    def attach_hitboxes(
        self, owner: ICollidableView, state: HitboxState
    ) -> None:
        """Attach a hitbox state to a managed owner (fixture model).

        Prefer ``add_object(owner, hitbox_state=state)`` when the owner is
        being registered. This method is for attaching later; it raises
        ``ValueError`` if the owner is not managed or the state is invalid.

        The state is not added as an object: broadphase enumerates the
        owner's body plus one entry per attached state, so removing the
        owner removes its states with it and an idle state (no active
        window) simply contributes nothing — no shapeless opt-in, no
        ghost entries.

        The manager reads ``owner``, ``collision_shapes``,
        ``collision_layer`` and ``collision_mask`` from the state each
        query; :class:`HitboxState` (or a game class mixing it in) is the
        expected type and is synced game-side per frame. Hits involving
        an attached state stay event-only: ``CollisionHit.resolve()``
        raises, ``hit.via_hitbox`` flags the hit, and the state is
        carried in ``hit.hitbox_a`` / ``hit.hitbox_b`` while
        ``object_a`` / ``object_b`` name the owners.
        """
        if self._find_object_index(owner) == -1:
            raise ValueError(
                f"Cannot attach hitboxes: owner {owner} is not in the "
                f"collision manager."
            )
        self._validate_hitbox_attachment(owner, state)
        self._hitbox_states.append(state)

    def detach_hitboxes(
        self,
        owner: ICollidableView,
        state: HitboxState | None = None,
    ) -> None:
        """Drop the owner's attached states (all of them, or one exact
        state). Idempotent: detaching what is not attached is a no-op."""
        if state is None:
            removed = [s for s in self._hitbox_states if s.owner is owner]
            self._hitbox_states = [
                s for s in self._hitbox_states if s.owner is not owner
            ]
        else:
            removed = [
                s for s in self._hitbox_states if s is state and s.owner is owner
            ]
            self._hitbox_states = [
                s
                for s in self._hitbox_states
                if not (s is state and s.owner is owner)
            ]
        for detached in removed:
            self._forget_hitbox_hits(detached)

    def attached_states(
        self, owner: ICollidableView
    ) -> tuple[HitboxState, ...]:
        """Snapshots of the states currently attached to the owner."""
        return tuple(s for s in self._hitbox_states if s.owner is owner)

    def remove_object(self, obj: ICollidableView) -> None:
        index = self._find_object_index(obj)
        if index == -1:
            warnings.warn(
                f"Object {obj} is not in the collision manager, skipping.",
                UserWarning,
                stacklevel=2,
            )
            return
        del self.objects[index]
        # Attached states die with their owner (fixture lifecycle).
        removed = [s for s in self._hitbox_states if s.owner is obj]
        self._hitbox_states = [
            s for s in self._hitbox_states if s.owner is not obj
        ]
        for state in removed:
            self._forget_hitbox_hits(state)
        for targets in self._hitbox_targets.values():
            targets.discard(id(obj))

    def clear(self) -> None:
        self.objects.clear()
        self._hitbox_states.clear()
        self._hitbox_windows.clear()
        self._hitbox_targets.clear()

    def _forget_hitbox_hits(self, state: HitboxState) -> None:
        state_id = id(state)
        self._hitbox_windows.pop(state_id, None)
        self._hitbox_targets.pop(state_id, None)

    def _refresh_hitbox_hits(self) -> None:
        """Reset a state's consumed targets when its window changes.

        The key includes the parsed ``HitWindow`` identity as well as its
        id and activation counter, so a different clip reusing ``hit_1``
        and a state reactivated between queries both start fresh.
        """
        for state in self._hitbox_states:
            state_id = id(state)
            window = state.window
            key = (
                state.window_id,
                id(window) if window is not None else None,
                state._activation,
            )
            if self._hitbox_windows.get(state_id) == key:
                continue
            self._hitbox_windows[state_id] = key
            self._hitbox_targets.pop(state_id, None)

    def _consume_hitbox_hit(self, hit: CollisionHit) -> bool:
        """Return False when this attached-state hit was already consumed.

        Body-vs-body hits always return True. A hitbox-vs-hitbox pair is
        consumed symmetrically: either side's existing record suppresses
        the contact, and acceptance records both sides so a later
        per-object query cannot report it again from the other owner.
        """
        state_a = hit.hitbox_a
        state_b = hit.hitbox_b
        if state_a is None and state_b is None:
            return True
        pairs: list[tuple[HitboxState, ICollidableView]] = []
        if state_a is not None:
            pairs.append((state_a, hit.object_b))
        if state_b is not None:
            pairs.append((state_b, hit.object_a))
        for state, target in pairs:
            if id(target) in self._hitbox_targets.get(id(state), ()):
                return False
        for state, target in pairs:
            self._hitbox_targets.setdefault(id(state), set()).add(id(target))
        return True

    def _cells_for_aabb(
        self,
        aabb: tuple[float, float, float, float],
    ) -> Iterator[tuple[int, int]]:
        left, top, right, bottom = aabb
        min_cell_x = floor(left / self.cell_size)
        max_cell_x = floor(right / self.cell_size)
        min_cell_y = floor(top / self.cell_size)
        max_cell_y = floor(bottom / self.cell_size)

        for cell_y in range(min_cell_y, max_cell_y + 1):
            for cell_x in range(min_cell_x, max_cell_x + 1):
                yield (cell_x, cell_y)

    def _object_aabb(
        self,
        obj: ICollidableView,
    ) -> tuple[float, float, float, float] | None:
        shapes = _get_shapes(obj)
        if not shapes:
            return None
        if len(shapes) == 1:
            return get_shape_aabb(obj.x, obj.y, shapes[0])
        return _combined_aabb(obj.x, obj.y, shapes)

    def _states_for(self, owner: ICollidableView) -> list[HitboxState]:
        return [s for s in self._hitbox_states if s.owner is owner]

    def _entry_aabb(
        self,
        entry: tuple[ICollidableView, _HitboxFixture | None],
    ) -> tuple[float, float, float, float] | None:
        owner, fixture = entry
        if fixture is None:
            return self._object_aabb(owner)
        shapes = fixture.collision_shapes
        if not shapes:
            return None
        if len(shapes) == 1:
            return get_shape_aabb(fixture.x, fixture.y, shapes[0])
        return _combined_aabb(fixture.x, fixture.y, shapes)

    def _entries(self) -> list[tuple[ICollidableView, _HitboxFixture | None]]:
        """Broadphase entries: one body entry per object, plus one entry
        per attached hitbox state, in registration order."""
        entries: list[tuple[ICollidableView, _HitboxFixture | None]] = []
        for obj in self.objects:
            entries.append((obj, None))
            for state in self._states_for(obj):
                entries.append((obj, _HitboxFixture(state)))
        return entries

    def _pair_hit(
        self,
        owner_a: ICollidableView,
        fixture_a: _HitboxFixture | None,
        owner_b: ICollidableView,
        fixture_b: _HitboxFixture | None,
    ) -> CollisionHit | None:
        subject_a = fixture_a if fixture_a is not None else owner_a
        subject_b = fixture_b if fixture_b is not None else owner_b
        hit = _check_collision_dyn(subject_a, subject_b)
        if hit is None:
            return None
        # Normalize to owners; carry the state for event-only attribution.
        hit.object_a = owner_a
        hit.object_b = owner_b
        hit.hitbox_a = fixture_a.state if fixture_a is not None else None
        hit.hitbox_b = fixture_b.state if fixture_b is not None else None
        return hit

    def check_all_collisions(self, *, hit_once: bool = False) -> list[CollisionHit]:
        """Each owner pair at most once per entry combination (j > i).

        Body-vs-body, body-vs-hitbox and hitbox-vs-hitbox (different
        owners) are all tested; an owner's own body and its sibling states
        are never paired. Hits with a hitbox side are event-only.

        With ``hit_once=True``, an attached state reports a given target
        at most once per active window. Body-vs-body hits are unchanged.
        """
        if hit_once:
            self._refresh_hitbox_hits()
        entries = self._entries()
        grid: dict[tuple[int, int], list[int]] = {}

        for index, entry in enumerate(entries):
            aabb = self._entry_aabb(entry)
            if aabb is None:
                continue
            for cell in self._cells_for_aabb(aabb):
                grid.setdefault(cell, []).append(index)

        hits: list[CollisionHit] = []
        for i, entry in enumerate(entries):
            aabb = self._entry_aabb(entry)
            if aabb is None:
                continue
            candidate_indices = self._candidate_entries(i, aabb, grid)
            for j in sorted(candidate_indices):
                if j <= i:
                    continue
                other = entries[j]
                if other[0] is entry[0]:
                    continue  # own body / sibling states: never paired
                hit = self._pair_hit(entry[0], entry[1], other[0], other[1])
                if hit is None:
                    continue
                if hit_once and not self._consume_hitbox_hit(hit):
                    continue
                hits.append(hit)
        return hits

    def _candidate_entries(
        self,
        index: int,
        aabb: tuple[float, float, float, float],
        grid: dict[tuple[int, int], list[int]],
    ) -> set[int]:
        candidates: set[int] = set()
        for cell in self._cells_for_aabb(aabb):
            candidates.update(grid.get(cell, ()))
        candidates.discard(index)
        return candidates

    def _check_subject(
        self,
        obj: ICollidableView,
        *,
        first_only: bool,
        hit_once: bool,
    ) -> list[CollisionHit]:
        """Shared body of check_object / check_object_first.

        The subject's body and each of its attached states are tested
        against every managed entry in insertion order (a managed object's
        own states follow its body). At most one hit is collected when
        ``first_only``. ``hit_once`` suppresses repeat attached-state hits
        for the same window and target."""
        if hit_once:
            self._refresh_hitbox_hits()
        subject_shapes = _get_shapes(obj)
        subject_fixtures = [
            _HitboxFixture(s) for s in self._states_for(obj)
        ]
        if not subject_shapes and not subject_fixtures:
            warnings.warn(
                f"Object {obj} has no collision shapes, skipping query: "
                f"gate on has_collision before querying.",
                UserWarning,
                stacklevel=4,
            )
            return []
        # A side without shapes cannot be tested as a body, but attached
        # states stay queryable (hitbox-only owners included).
        subject_sides: list[_HitboxFixture | None] = []
        if subject_shapes:
            subject_sides.append(None)
        subject_sides.extend(subject_fixtures)

        hits: list[CollisionHit] = []
        for other in self.objects:
            if other is obj:
                continue
            other_sides: list[_HitboxFixture | None] = []
            if _get_shapes(other):
                other_sides.append(None)
            other_sides.extend(
                _HitboxFixture(s) for s in self._states_for(other)
            )
            for fixture_a in subject_sides:
                for fixture_b in other_sides:
                    hit = self._pair_hit(obj, fixture_a, other, fixture_b)
                    if hit is None:
                        continue
                    if hit_once and not self._consume_hitbox_hit(hit):
                        continue
                    hits.append(hit)
                    if first_only:
                        break
                if first_only and hits:
                    break
            if first_only and hits:
                break
        return hits

    def check_object(
        self, obj: ICollidableView, *, hit_once: bool = False
    ) -> list[CollisionHit]:
        """Subject need not be managed; self skipped by identity; shapeless warns.

        Covers the subject's body and its attached hitbox states against
        every managed body and attached state. ``hit_once`` suppresses
        repeat attached-state hits for the same window and target."""
        return self._check_subject(obj, first_only=False, hit_once=hit_once)

    def check_object_first(
        self, obj: ICollidableView, *, hit_once: bool = False
    ) -> CollisionHit | None:
        """First fresh hit in insertion order; same subject rules as check_object."""
        hits = self._check_subject(obj, first_only=True, hit_once=hit_once)
        return hits[0] if hits else None

