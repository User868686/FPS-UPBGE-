
import bge
import time

from mathutils import Vector, Matrix

import weapon_effects


# ==================================================
# CONFIGURACAO
# ==================================================

TRACER_NAME = "BulletTracer_template"

TRACER_LENGTH = 1.5
TRACER_SPEED = 400.0


# ==================================================
# ESTADO GLOBAL
# ==================================================

active_tracers = []

tracer_template = None


# ==================================================
# OBTER TEMPLATE
# ==================================================

def get_template():

    global tracer_template

    if tracer_template is not None:
        return tracer_template

    # GARANTIR CARREGAMENTO DA BIBLIOTECA

    weapon_effects.load_particle_library()

    scene = bge.logic.getCurrentScene()

    tracer_template = scene.objectsInactive.get(
        TRACER_NAME
    )

    if tracer_template is None:

        print(
            "ERRO: TEMPLATE NAO ENCONTRADO:",
            TRACER_NAME
        )

    else:

        print(
            "TEMPLATE ENCONTRADO:",
            tracer_template.name
        )

    return tracer_template


# ==================================================
# CRIAR ORIENTACAO DO TRACER
# ==================================================

def get_orientation(start, end, camera):

    movement = end - start

    if movement.length < 0.0001:
        return None

    x_axis = movement.normalized()

    center = (start + end) * 0.5

    z_axis = camera.worldPosition - center

    z_axis -= x_axis * z_axis.dot(x_axis)

    if z_axis.length < 0.0001:

        z_axis = (
            camera.worldOrientation *
            Vector((0, 1, 0))
        )

        z_axis -= x_axis * z_axis.dot(x_axis)

    if z_axis.length < 0.0001:
        return None

    z_axis.normalize()

    y_axis = z_axis.cross(x_axis)

    if y_axis.length < 0.0001:
        return None

    y_axis.normalize()

    z_axis = x_axis.cross(y_axis)

    z_axis.normalize()

    return Matrix(
        (x_axis, y_axis, z_axis)
    ).transposed()


# ==================================================
# CRIAR NOVO TRACER
# ==================================================


def show(start, end, camera, muzzle_point=None):
    scene = bge.logic.getCurrentScene()

    template = get_template()
    if template is None:
        return

    if muzzle_point is None:
        muzzle_point = scene.objects.get("Muzzle_Point")

    if muzzle_point is None:
        print("ERRO: MUZZLE_POINT NAO ENCONTRADO!")
        return

    if camera is None:
        print("ERRO: CAMERA NAO ENCONTRADA!")
        return

    # Origem real do tracer: ponta do cano
    start = muzzle_point.worldPosition.copy()
    end = Vector(end)

    movement = end - start
    distance = movement.length

    if distance < 0.05:
        return

    orientation = get_orientation(start, end, camera)

    if orientation is None:
        return

    try:
        # Instancia o tracer usando o Muzzle_Point como referencia
        tracer = scene.addObject(template, muzzle_point, 0)

        if tracer is None:
            print("ERRO: ADDOBJECT NAO CRIOU O TRACER!")
            return

    except Exception as error:
        print("ERRO AO CRIAR TRACER:", error)
        return

    direction = movement.normalized()

    tracer.worldOrientation = orientation
    tracer.worldScale = (TRACER_LENGTH, 1.0, 1.0)

    # A ponta dianteira do tracer começa exatamente no cano
    tracer.worldPosition = start - direction * (TRACER_LENGTH * 0.5)

    tracer.setVisible(True, True)

    tracer_data = {
        "object": tracer,
        "start": start.copy(),
        "direction": direction,
        "distance": distance,
        "time": time.time(),
        "debug_updated": False
    }

    active_tracers.append(tracer_data)

    print(
        "TRACER CRIADO NO MUZZLE:",
        tracer.name,
        "| DISTANCIA:",
        round(distance, 2),
        "| ATIVOS:",
        len(active_tracers)
    )


# ==================================================
# ATUALIZAR TRACERS
# ==================================================

def update():

    if not active_tracers:
        return

    current_time = time.time()

    for tracer_data in active_tracers[:]:

        tracer = tracer_data["object"]

        # DIAGNOSTICO DA ATUALIZACAO

        if not tracer_data["debug_updated"]:

            print(
                "TRACER UPDATE FUNCIONANDO:",
                tracer.name
            )

            tracer_data["debug_updated"] = True

        # CALCULAR DISTANCIA PERCORRIDA

        elapsed = (
            current_time - tracer_data["time"]
        )

        travelled = TRACER_SPEED * elapsed

        # CHEGOU AO DESTINO

        if travelled >= tracer_data["distance"]:

            tracer.endObject()

            active_tracers.remove(tracer_data)

            print(
                "TRACER FINALIZADO | ATIVOS:",
                len(active_tracers)
            )

            continue

        # CALCULAR POSICAO

        position = (
            tracer_data["start"]
            + tracer_data["direction"] * travelled
            - tracer_data["direction"] * (TRACER_LENGTH * 0.5)
        )

        tracer.worldPosition = position


# ==================================================
# MAIN
# ==================================================

def main():

    update()
