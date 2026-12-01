
import bge
import blf
import bgl


# ============================================================
# CONFIGURACAO
# ============================================================

TEXT_SIZE = 12

HEIGHT_OFFSET = 0.45

TEXT_LINE_SPACING = 14

TEXT_COLOR = (1.0, 1.0, 0.2, 1.0)


# ============================================================
# IDENTIFICADORES
# ============================================================

_next_id = 1


# ============================================================
# DESENHO DO DEBUG DOS PICKUPS
# ============================================================

def draw_weapon_debug():

    global _next_id

    scene = bge.logic.getCurrentScene()
    camera = scene.active_camera

    if camera is None:
        return

    width = bge.render.getWindowWidth()
    height = bge.render.getWindowHeight()

    if width <= 0 or height <= 0:
        return

    # ========================================================
    # PROJECAO 2D
    # ========================================================

    bgl.glMatrixMode(bgl.GL_PROJECTION)
    bgl.glLoadIdentity()
    bgl.gluOrtho2D(0, width, 0, height)

    bgl.glMatrixMode(bgl.GL_MODELVIEW)
    bgl.glLoadIdentity()

    font_id = 0

    blf.size(font_id, TEXT_SIZE, 72)

    # ========================================================
    # PERCORRER OS PICKUPS
    # ========================================================

    for obj in scene.objects:

        if not obj.get("is_weapon_pickup", False):
            continue

        weapon_id = obj.get("weapon_id", "")

        if not weapon_id:
            continue

        # ====================================================
        # TIPO DO PICKUP
        # ====================================================

        pickup_type = obj.get("pickup_type", "weapon")

        if pickup_type == "ammo":
            type_label = "AMMO"
        else:
            type_label = "WEAPON"

        # ====================================================
        # ID UNICO DA INSTANCIA
        # ====================================================

        if not obj.get("_debug_instance_id", 0):

            obj["_debug_instance_id"] = _next_id
            _next_id += 1

        unique_id = obj["_debug_instance_id"]

        # ====================================================
        # POSICAO 3D
        # ====================================================

        world_pos = obj.worldPosition.copy()
        world_pos.z += HEIGHT_OFFSET

        screen_pos = camera.getScreenPosition(world_pos)

        # ====================================================
        # VERIFICAR SE ESTA NA FRENTE DA CAMERA
        # ====================================================

        camera_local = (
            camera.worldOrientation.inverted().to_3x3()
            * (world_pos - camera.worldPosition)
        )

        if camera_local.z >= 0:
            continue

        x = screen_pos[0] * width
        y = (1.0 - screen_pos[1]) * height

        if not (0 <= x <= width and 0 <= y <= height):
            continue

        # ====================================================
        # DADOS DO PICKUP
        # ====================================================

        magazine = obj.get("pickup_magazine", 0)
        reserve = obj.get("pickup_reserve", 0)

        ignore = obj.get("pickup_ignore_player", False)

        # ====================================================
        # INFORMACOES EXIBIDAS
        # ====================================================

        lines = [
            str(weapon_id).upper() + " #" + str(unique_id),
            "Type: " + type_label,
            "Object: " + obj.name,
            "ID: " + str(weapon_id),
            "Ammo: " + str(magazine) + "/" + str(reserve),
            "Ignore: " + str(ignore)
        ]

        # ====================================================
        # DESENHO DO TEXTO
        # ====================================================

        bgl.glColor4f(
            TEXT_COLOR[0],
            TEXT_COLOR[1],
            TEXT_COLOR[2],
            TEXT_COLOR[3]
        )

        for i, line in enumerate(lines):

            blf.position(
                font_id,
                x,
                y + (i * TEXT_LINE_SPACING),
                0
            )

            blf.draw(font_id, line)


# ============================================================
# REGISTRO DO CALLBACK
# ============================================================

def main():

    scene = bge.logic.getCurrentScene()

    if not scene.get("_weapon_debug_registered", False):

        scene.post_draw.append(draw_weapon_debug)

        scene["_weapon_debug_registered"] = True
