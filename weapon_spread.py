
import math
import random
from mathutils import Vector


# ==========================================
# ESTADO INTERNO
# ==========================================

_current_state = "idle"
_accumulated_spread = 0.0
_base_spread = 0.0


# ==========================================
# ATUALIZAR SPREAD
# ==========================================

def update(config, dt, state):

    global _current_state
    global _accumulated_spread
    global _base_spread

    _current_state = state

    dt = max(0.0, min(dt, 0.05))

    # DISPERSAO BASE CONFORME MOVIMENTO

    spread_options = {
        "idle": "spread_idle",
        "walk": "spread_walk",
        "run": "spread_run",
        "jump": "spread_jump"
    }

    option = spread_options.get(state, "spread_idle")

    _base_spread = config.getfloat(
        "ACCURACY",
        option,
        fallback=0.5
    )

    # RECUPERACAO DA PRECISAO

    recovery = config.getfloat(
        "ACCURACY",
        "spread_recovery",
        fallback=2.0
    )

    _accumulated_spread = max(
        0.0,
        _accumulated_spread - recovery * dt
    )


# ==========================================
# AUMENTAR DISPERSAO POR DISPARO
# ==========================================

def add_shot(config):

    global _accumulated_spread

    spread_per_shot = config.getfloat(
        "ACCURACY",
        "spread_per_shot",
        fallback=0.25
    )

    max_spread = config.getfloat(
        "ACCURACY",
        "max_spread",
        fallback=4.0
    )

    _accumulated_spread = min(
        _accumulated_spread + spread_per_shot,
        max_spread
    )


# ==========================================
# OBTER DISPERSAO TOTAL
# ==========================================

def get_current_spread():

    return _base_spread + _accumulated_spread


# ==========================================
# APLICAR DISPERSAO NA DIRECAO DO TIRO
# ==========================================

def apply(direction):

    direction = Vector(direction).normalized()

    spread_degrees = get_current_spread()

    if spread_degrees <= 0.0:
        return direction

    spread_radians = math.radians(spread_degrees)

    # BASE PARA CALCULO DA DISPERSAO

    reference = Vector((0.0, 0.0, 1.0))

    if abs(direction.dot(reference)) > 0.99:
        reference = Vector((1.0, 0.0, 0.0))

    right = direction.cross(reference).normalized()
    up = right.cross(direction).normalized()

    # ANGULO E DISTANCIA ALEATORIOS

    angle = random.uniform(
        0.0,
        math.pi * 2.0
    )

    radius = math.sqrt(random.random()) * math.tan(
        spread_radians
    )

    offset = (
        right * math.cos(angle) * radius
        +
        up * math.sin(angle) * radius
    )

    return (direction + offset).normalized()


# ==========================================
# REINICIAR SISTEMA
# ==========================================

def reset():

    global _current_state
    global _accumulated_spread
    global _base_spread

    _current_state = "idle"
    _accumulated_spread = 0.0
    _base_spread = 0.0
