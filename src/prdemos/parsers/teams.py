"""Team-related messages: FOB, Rally, Squad, Tickets."""

from dataclasses import dataclass

from .buffer import Buffer, Position


@dataclass(slots=True)
class FobAdd:
    id: int
    team: int
    position: Position


@dataclass(slots=True)
class FobsAdd:
    fobs: list[FobAdd]


@dataclass(slots=True)
class FobRemove:
    id: int


@dataclass(slots=True)
class FobsRemove:
    fobs: list[FobRemove]


@dataclass(slots=True)
class RallyAdd:
    team_and_squad: int
    position: Position


@dataclass(slots=True)
class RallyRemove:
    team_and_squad: int


@dataclass(slots=True)
class SquadName:
    team_and_squad: int
    squad_name: str


@dataclass(slots=True)
class SLOrder:
    team_and_squad: int
    order_type: int
    position: Position


@dataclass(slots=True)
class SLOrders:
    orders: list[SLOrder]


@dataclass(slots=True)
class Tickets:
    tickets: int


def parse_fob_add(buf: Buffer) -> FobsAdd:
    fobs = []
    while buf.remaining() > 0:
        fobs.append(FobAdd(
            id=buf.read_int32(),
            team=buf.read_int8(),
            position=buf.read_position(),
        ))
    return FobsAdd(fobs)


def parse_fob_remove(buf: Buffer) -> FobsRemove:
    fobs = []
    while buf.remaining() > 0:
        fobs.append(FobRemove(id=buf.read_int32()))
    return FobsRemove(fobs)


def parse_rally_add(buf: Buffer) -> RallyAdd:
    return RallyAdd(buf.read_uint8(), buf.read_position())


def parse_rally_remove(buf: Buffer) -> RallyRemove:
    return RallyRemove(buf.read_uint8())


def parse_squad_name(buf: Buffer) -> SquadName:
    return SquadName(buf.read_uint8(), buf.read_string())


def parse_sl_orders(buf: Buffer) -> SLOrders:
    orders = []
    while buf.remaining() > 0:
        orders.append(SLOrder(
            team_and_squad=buf.read_uint8(),
            order_type=buf.read_uint8(),
            position=buf.read_position(),
        ))
    return SLOrders(orders)


def parse_tickets(buf: Buffer) -> Tickets:
    return Tickets(buf.read_int16())
