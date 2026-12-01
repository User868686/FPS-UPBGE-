
import bge
from mathutils import Vector

import weapon_spread
import weapon_tracer


# ==================================================
# CONFIGURACAO
# ==================================================

MAX_DISTANCE = 100.0


# ==================================================
# EXECUTAR RAYCAST
# ==================================================

def fire_raycast(muzzle_point=None):

    scene = bge.logic.getCurrentScene()
    player = scene.objects.get("Player")
    camera = scene.objects.get("Camera")
    shoot_origin = scene.objects.get("Shoot_Origin")

    if shoot_origin is None:
        print("ERRO: SHOOT_ORIGIN NAO ENCONTRADO!")
        return None, None, None

    if camera is None:
        print("ERRO: CAMERA NAO ENCONTRADA!")
        return None, None, None

    origin = shoot_origin.worldPosition.copy()

    # DIRECAO ORIGINAL DO RAYCAST

    direction = (
        shoot_origin.worldOrientation *
        Vector((0.0, 1.0, 0.0))
    ).normalized()

    # APLICAR SPREAD

    direction = weapon_spread.apply(direction)

    target = origin + direction * MAX_DISTANCE

    current_origin = origin.copy()
    remaining_distance = MAX_DISTANCE

    # IGNORAR O PLAYER E CONTINUAR O RAYCAST

    while remaining_distance > 0.01:

        hit_object, hit_point, hit_normal = shoot_origin.rayCast(
            target,
            current_origin,
            remaining_distance
        )

        if hit_object is None:
            break

        # SE FOR O PLAYER, CONTINUAR O RAYCAST

        if hit_object.name == "Player":

            distance_to_hit = (
                hit_point - current_origin
            ).length

            current_origin = (
                hit_point + direction * 0.02
            )

            remaining_distance -= distance_to_hit + 0.02

            continue

        # OBJETO VALIDO ATINGIDO

        print("ALVO ATINGIDO:", hit_object.name)
        print("PONTO DE IMPACTO:", hit_point)
        print("NORMAL DO IMPACTO:", hit_normal)

        # TRACER ATE O PONTO DE IMPACTO

        try:

            weapon_tracer.show(origin, hit_point, camera, muzzle_point)

        except Exception as erro:

            print("ERRO NO TRACER:", erro)

        # EFEITOS DE IMPACTO

        try:

            import weapon_effects

            weapon_effects.spawn(
                hit_point,
                hit_normal,
                hit_object
            )

        except Exception as erro:

            print("ERRO NOS EFEITOS DE IMPACTO:", erro)

        return hit_object, hit_point, hit_normal

    # NENHUM OBJETO ATINGIDO

    print("DISPARO: NENHUM OBJETO VALIDO ATINGIDO!")

    # TRACER ATE A DISTANCIA MAXIMA

    try:

        weapon_tracer.show(origin, target, camera, muzzle_point)

    except Exception as erro:

        print("ERRO NO TRACER:", erro)

    return None, None, None
