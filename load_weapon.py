
import bge
import sys
import time
import math
import bgl
import blf
from mathutils import Matrix
import weapon_registry

scripts_path = bge.logic.expandPath("//Scripts")

if scripts_path not in sys.path:
    sys.path.append(scripts_path)

import weapon_base
import weapon_audio
print("WEAPON AUDIO:", weapon_audio.__file__)
print("INITIALIZE:", weapon_audio.initialize)
import weapon_raycast
import weapon_effects
import weapon_spread
import weapon_recoil
import weapon_tracer
import weapon_world
import weapon_inventory
import weapon_spawner

# ==================================================
# HUD
# ==================================================

# ============================================================
# WEAPON HUD
# ============================================================

HUD_FONT_ID = 0

HUD_WHITE = (0.92, 0.96, 1.0, 1.0)
HUD_CYAN = (0.15, 0.85, 1.0, 1.0)
HUD_RED = (1.0, 0.12, 0.12, 1.0)

HUD_PANEL = (0.015, 0.035, 0.055, 0.88)
HUD_GRID = (0.25, 0.55, 0.65, 0.35)

HUD_CROSSHAIR_SIZE = 7
HUD_CROSSHAIR_GAP = 5

HUD_BLINK_TIME = 0.0


def hud_draw_rect(x, y, width, height, color):

    bgl.glColor4f(*color)

    bgl.glBegin(bgl.GL_QUADS)

    bgl.glVertex2f(x, y)
    bgl.glVertex2f(x + width, y)
    bgl.glVertex2f(x + width, y + height)
    bgl.glVertex2f(x, y + height)

    bgl.glEnd()


def hud_draw_text(text, x, y, size, color):

    blf.size(HUD_FONT_ID, size, 72)

    bgl.glColor4f(*color)

    blf.position(HUD_FONT_ID, x, y, 0)

    blf.draw(HUD_FONT_ID, str(text))


# ============================================================
# MIRA
# ============================================================

def hud_draw_crosshair(width, height):

    center_x = width / 2.0
    center_y = height / 2.0

    size = HUD_CROSSHAIR_SIZE
    gap = HUD_CROSSHAIR_GAP

    outer = 1
    inner = 1

    # CONTORNO SUPERIOR
    hud_draw_rect(
        center_x - outer / 2.0,
        center_y + gap - 1,
        outer,
        size + 2,
        HUD_CYAN
    )

    # CONTORNO INFERIOR
    hud_draw_rect(
        center_x - outer / 2.0,
        center_y - gap - size - 1,
        outer,
        size + 2,
        HUD_CYAN
    )

    # CONTORNO ESQUERDO
    hud_draw_rect(
        center_x - gap - size - 1,
        center_y - outer / 2.0,
        size + 2,
        outer,
        HUD_CYAN
    )

    # CONTORNO DIREITO
    hud_draw_rect(
        center_x + gap - 1,
        center_y - outer / 2.0,
        size + 2,
        outer,
        HUD_CYAN
    )

    # TRAÇOS BRANCOS
    hud_draw_rect(
        center_x - inner / 2.0,
        center_y + gap,
        inner,
        size,
        HUD_WHITE
    )

    hud_draw_rect(
        center_x - inner / 2.0,
        center_y - gap - size,
        inner,
        size,
        HUD_WHITE
    )

    hud_draw_rect(
        center_x - gap - size,
        center_y - inner / 2.0,
        size,
        inner,
        HUD_WHITE
    )

    hud_draw_rect(
        center_x + gap,
        center_y - inner / 2.0,
        size,
        inner,
        HUD_WHITE
    )


# ============================================================
# PAINEL DE MUNICÃO
# ============================================================

def hud_draw_ammo_panel(width, magazine, reserve):

    panel_width = 210
    panel_height = 82

    x = width - panel_width - 30
    y = 28

    # FUNDO
    hud_draw_rect(
        x,
        y,
        panel_width,
        panel_height,
        HUD_PANEL
    )

    # DETALHE LATERAL
    hud_draw_rect(
        x,
        y,
        3,
        panel_height,
        HUD_CYAN
    )

    # LINHA SUPERIOR
    hud_draw_rect(
        x + 3,
        y + panel_height - 2,
        panel_width - 3,
        2,
        (0.15, 0.65, 0.8, 0.6)
    )

    # TITULO
    hud_draw_text(
        "AMMUNITION",
        x + 15,
        y + 58,
        10,
        HUD_CYAN
    )

    # CARREGADOR
    hud_draw_text(
        magazine,
        x + 15,
        y + 14,
        36,
        HUD_WHITE
    )

    # SEPARADOR
    hud_draw_rect(
        x + 105,
        y + 17,
        1,
        29,
        HUD_GRID
    )

    # BARRA
    hud_draw_text(
        "/",
        x + 117,
        y + 21,
        20,
        HUD_CYAN
    )

    # RESERVA
    hud_draw_text(
        reserve,
        x + 143,
        y + 20,
        23,
        (0.65, 0.78, 0.85, 1.0)
    )


# ============================================================
# ALERTA DE MUNICÃO
# ============================================================

def hud_draw_no_ammo(width, height):

    global HUD_BLINK_TIME

    alpha = (
        math.sin(HUD_BLINK_TIME * 4.0) + 1.0
    ) / 2.0

    alpha = 0.25 + alpha * 0.65

    text = "NO AMMO"

    blf.size(HUD_FONT_ID, 18, 72)

    text_width = blf.dimensions(
        HUD_FONT_ID,
        text
    )[0]

    x = (width - text_width) / 2.0
    y = height / 2.0 + 30

    hud_draw_text(
        text,
        x + 1,
        y - 1,
        18,
        (0.0, 0.0, 0.0, alpha)
    )

    hud_draw_text(
        text,
        x,
        y,
        18,
        (1.0, 0.12, 0.12, alpha)
    )


# ============================================================
# DESENHO PRINCIPAL
# ============================================================

def draw_weapon_hud():

    global HUD_BLINK_TIME

    # CONSULTAR INVENTARIO
    weapon_id = weapon_inventory.get_equipped()

    ammo = None

    if weapon_id is not None:
        ammo = weapon_inventory.get_ammo(weapon_id)

    has_weapon = ammo is not None

    magazine = 0
    reserve = 0

    if has_weapon:

        magazine = int(ammo.get("magazine", 0))
        reserve = int(ammo.get("reserve", 0))

    no_ammo = (
        has_weapon and
        magazine <= 0 and
        reserve <= 0
    )

    width = bge.render.getWindowWidth()
    height = bge.render.getWindowHeight()

    dt = bge.logic.getFrameTime()

    dt = max(0.0, min(dt, 0.1))

    if no_ammo:
        HUD_BLINK_TIME += dt

    # SALVAR ESTADO OPENGL
    bgl.glPushAttrib(bgl.GL_ALL_ATTRIB_BITS)

    # PROJECAO 2D
    bgl.glMatrixMode(bgl.GL_PROJECTION)
    bgl.glPushMatrix()
    bgl.glLoadIdentity()

    bgl.gluOrtho2D(
        0,
        width,
        0,
        height
    )

    bgl.glMatrixMode(bgl.GL_MODELVIEW)
    bgl.glPushMatrix()
    bgl.glLoadIdentity()

    bgl.glDisable(bgl.GL_DEPTH_TEST)

    bgl.glEnable(bgl.GL_BLEND)

    bgl.glBlendFunc(
        bgl.GL_SRC_ALPHA,
        bgl.GL_ONE_MINUS_SRC_ALPHA
    )

    # MIRA
    hud_draw_crosshair(width, height)

    # PAINEL DE MUNICÃO
    if has_weapon:

        hud_draw_ammo_panel(
            width,
            magazine,
            reserve
        )

    # ALERTA
    if no_ammo:

        hud_draw_no_ammo(
            width,
            height
        )

    # RESTAURAR OPENGL
    bgl.glMatrixMode(bgl.GL_MODELVIEW)
    bgl.glPopMatrix()

    bgl.glMatrixMode(bgl.GL_PROJECTION)
    bgl.glPopMatrix()

    bgl.glMatrixMode(bgl.GL_MODELVIEW)

    bgl.glPopAttrib()

 # MUZZLE POINT
def get_muzzle_point(armature, muzzle_name="Muzzle_Point"):

    if armature is None:
        return None

    try:

        for obj in armature.childrenRecursive:

            if obj.name == muzzle_name:
                return obj

    except Exception as erro:

        print("ERRO AO BUSCAR MUZZLE_POINT:", erro)

    return None


# ==================================================
# LIMPAR O ESTADO DE UMA ARMA QUE DEIXOU DE SER A EQUIPADA
# ==================================================

def deactivate_weapon(data, weapon_id):

    if weapon_id is None:
        return

    # A RECARGA E CANCELADA AO TROCAR (A MUNICAO JA
    # TRANSFERIDA E PRESERVADA PELO weapon_base).

    weapon_base.interrupt_reload(data, weapon_id)

    data[weapon_id + "_auto_reload_pending"] = False
    data[weapon_id + "_draw_active"] = False
    data[weapon_id + "_burst_remaining"] = 0
    data[weapon_id + "_semi_pending"] = False
    data[weapon_id + "_empty_pose_needed"] = False

    ammo = weapon_inventory.get_ammo(weapon_id)

    if ammo is not None:

        ammo["empty_hold_pending"] = False
        ammo["empty_hold_active"] = False

    armature = data.get(weapon_id + "_armature")

    if armature is not None:

        armature.stopAction(0)
        armature.stopAction(1)

    weapon_audio.stop_all()


# ==================================================
# VISIBILIDADE DOS VIEW MODELS
# ==================================================

def set_weapon_viewmodel_visible(weapon_id, visible, config):

    scene = bge.logic.getCurrentScene()

    if config is None:

        print("CONFIGURACAO NAO ENCONTRADA:", weapon_id)
        return

    root_name = config.get("WEAPON", "root")
    armature_name = config.get("WEAPON", "armature")
    mesh_name = config.get("WEAPON", "mesh")

    model_names = [
        root_name,
        armature_name,
        mesh_name
    ]

    for name in model_names:

        obj = scene.objects.get(name)

        if obj is not None:

            obj.setVisible(visible, True)

        else:

            print("OBJETO NAO ENCONTRADO:", name)


# ==================================================
# VISIBILIDADE DOS BRACOS COMPARTILHADOS
# ==================================================

# ==================================================
# ANIMAR ARMA E BRACOS SIMULTANEAMENTE
# ==================================================

def play_weapon_and_arms_animation(
    weapon_armature,
    arms_armature,
    action_name,
    start_frame,
    end_frame,
    layer=0,
    blendin=0
):

    if weapon_armature is not None:
        weapon_armature.playAction(
            action_name,
            start_frame,
            end_frame,
            layer=layer,
            priority=0,
            blendin=blendin,
            play_mode=0
        )

    if arms_armature is not None:
        print("ARMS ACTION:", action_name)
        print("ARMS ARMATURE:", arms_armature.name)
        print("ARMS ACTION EXECUTADA")

        arms_armature.playAction(
        action_name,
        start_frame,
        end_frame,
        layer=layer,
        priority=0,
        blendin=0,
        play_mode=0
)
        


def stop_weapon_and_arms_animation(
    weapon_armature,
    arms_armature
):

    if weapon_armature is not None:
        weapon_armature.stopAction(0)
        weapon_armature.stopAction(1)

    if arms_armature is not None:
        arms_armature.stopAction(0)
        arms_armature.stopAction(1)


def set_arms_visible(visible):

    scene = bge.logic.getCurrentScene()
    arms_root = scene.objects.get("Arms_Root")

    if arms_root is not None:
        arms_root.setVisible(visible, True)
    else:
        print("ARMS_ROOT NAO ENCONTRADO!")

# ==================================================
# PARAR ANIMACOES DA ARMA E DOS BRACOS
# ==================================================

def stop_weapon_and_arms_animation(
    weapon_armature,
    arms_armature
):

    if weapon_armature is not None:

        weapon_armature.stopAction(0)
        weapon_armature.stopAction(1)

    if arms_armature is not None:

        arms_armature.stopAction(0)
        arms_armature.stopAction(1)


# ==================================================
# CONTROLAR VISIBILIDADE DOS BRACOS
# ==================================================

def set_arms_visible(visible):

    scene = bge.logic.getCurrentScene()

    arms_root = scene.objects.get("Arms_Root")

    if arms_root is not None:

        arms_root.setVisible(visible, True)

    else:

        print("ARMS_ROOT NAO ENCONTRADO!")









# ==================================================
# SISTEMA PRINCIPAL
# ==================================================

def main():
    
    scene = bge.logic.getCurrentScene()

    if not scene.get("weapon_hud_registered", False):

        scene.post_draw.append(draw_weapon_hud)

        scene["weapon_hud_registered"] = True

        print("WEAPON HUD INICIALIZADA!")
    logic = bge.logic
    data = logic.globalDict
    now = time.time()
    # ==============================================
    # CARREGAR BRACOS COMPARTILHADOS
    # ==============================================

    if not data.get("arms_library_loaded", False):

        arms_file = logic.expandPath(
            "//Weapons/Hands/t_arms.blend"
        )

        try:

            print("CARREGANDO BRACOS...")

            logic.LibLoad(
                arms_file,
                "Scene",
                load_actions=True,
                verbose=True
            )

            data["arms_library_loaded"] = True

            print("BIBLIOTECA DOS BRACOS CARREGADA!")

        except Exception as erro:

            print("ERRO AO CARREGAR BRACOS:", erro)

            return
    # ==============================================
    # INVENTARIO E ARMAS DO MUNDO
    # ==============================================

    if "weapon_inventory" not in data:
        data["weapon_inventory"] = weapon_inventory.create_inventory()

    weapon_world.update()

    weapon_spawner.main()
    


    # ==============================================
    # COLETAR ARMAS COM E
    # ==============================================

    keyboard = logic.keyboard

    e_pressed = (
        logic.KX_INPUT_JUST_ACTIVATED
        in keyboard.inputs[bge.events.EKEY].queue
    )

    if e_pressed:

        player = logic.getCurrentScene().objects.get("Player")

        if player is not None:

            result = weapon_world.collect(player)

            collected, weapon_id, duplicate, added, discarded = result

            if collected:

                print("COLETA CONFIRMADA:", weapon_id)

                if weapon_id is not None:

                    data[weapon_id + "_dropped"] = False

                    print("===== DEBUG REEQUIP =====")
                    print("WEAPON:", weapon_id)
                    print("DUPLICATE:", duplicate)
                    print("INITIALIZED:", data.get(weapon_id + "_test_initialized", False))
                    print("DROPPED:", data.get(weapon_id + "_dropped", False))

                    # ==========================================
                    # ATUALIZAR ESTADO APOS COLETAR MUNICACAO
                    # ==========================================

                    if duplicate and added > 0:

                        collected_ammo = weapon_inventory.get_ammo(weapon_id)

                        if collected_ammo is not None:

                            was_empty_hold = (
                                collected_ammo.get("empty_hold_pending", False)
                                or collected_ammo.get("empty_hold_active", False)
                            )

                            # A munição chegou: liberar a pose de arma vazia.
                            collected_ammo["empty_hold_pending"] = False
                            collected_ammo["empty_hold_active"] = False

                            data[weapon_id + "_ammo"] = collected_ammo
                            data[weapon_id + "_ammo_initialized"] = True

                            armature = data.get(weapon_id + "_armature")
                            weapon_config = data.get(weapon_id + "_config")

                            reload_active_key = weapon_id + "_reload_active"
                            auto_reload_key = weapon_id + "_auto_reload_pending"
                            burst_remaining_key = weapon_id + "_burst_remaining"
                            semi_pending_key = weapon_id + "_semi_pending"

                            # Se o carregador está vazio, recarregar assim que possível.
                            if (
                                collected_ammo["magazine"] <= 0
                                and collected_ammo["reserve"] > 0
                            ):
                                data[burst_remaining_key] = 0
                                data[semi_pending_key] = False

                                if not data.get(reload_active_key, False):

                                    if armature is not None and weapon_config is not None:

                                        data[auto_reload_key] = False
                                        armature.stopAction(0)

                                        reload_started = weapon_base.start_reload(
                                            armature,
                                            weapon_config,
                                            collected_ammo,
                                            data,
                                            weapon_id
                                        )

                                        if reload_started:
                                            print(
                                                "RECARGA AUTOMATICA INICIADA APOS COLETA:",
                                                weapon_id
                                            )
                                        else:
                                            # Tentar novamente quando a arma estiver pronta.
                                            data[auto_reload_key] = True
                                            print(
                                                "RECARGA APOS COLETA AGUARDANDO:",
                                                weapon_id
                                            )

                                    else:
                                        # O viewmodel ou a configuração ainda não está pronto.
                                        data[auto_reload_key] = True
                                        print(
                                            "RECARGA APOS COLETA AGUARDANDO VIEWMODEL:",
                                            weapon_id
                                        )

                            # Se já há bala no carregador, sair da pose vazia para idle.
                            elif (
                                was_empty_hold
                                and not data.get(reload_active_key, False)
                                and armature is not None
                                and weapon_config is not None
                            ):
                                armature.stopAction(0)

                                weapon_base.play_weapon_animation(
                                    armature,
                                    weapon_config,
                                    "idle"
                                )

                            print("ESTADO DE ARMA VAZIA ATUALIZADO:", weapon_id)

                    # ==========================================
                    # REEQUIPAR GLOCK DESCARTADA
                    # ==========================================

                    if (
                        not duplicate
                        and data.get(weapon_id + "_test_initialized", False)
                        and weapon_inventory.get_equipped() == weapon_id
                    ):

                        reequip_config = data.get(weapon_id + "_config")
                        armature = data.get(weapon_id + "_armature")

                        print("===== REEQUIPAR =====")
                        print("ARMA:", weapon_id)
                        print("ARMATURE:", armature)
                        print("CONFIG:", reequip_config)

                        if (
                            armature is not None
                            and reequip_config is not None
                        ):

                            set_weapon_viewmodel_visible(
                                weapon_id,
                                True,
                                reequip_config
                            )

                            set_arms_visible(True)

                            data[weapon_id + "_draw_active"] = True

                            data["active_viewmodel_weapon"] = weapon_id

                            # LIMPAR ANIMACOES ANTERIORES
                            stop_weapon_and_arms_animation(
                                armature,
                                data.get("arms_armature")
                            )

                            # INICIAR DRAW
                            weapon_base.play_weapon_animation(
                                armature,
                                reequip_config,
                                "draw"
                            )

                            print("DRAW SOLICITADO:", weapon_id)

                        else:
                            print("ERRO: ARMATURE OU CONFIG ESTA NONE!")

                        print("ARMA REEQUIPADA:", weapon_id)






    # ==============================================
    # INICIALIZAR BRACOS COMPARTILHADOS
    # ==============================================

    if not data.get("arms_initialized", False):

        scene = logic.getCurrentScene()

        arms_root = scene.objects.get("Arms_Root")

        arms_armature = scene.objects.get(
            "v_hands_sporty_part1_skeleton"
        )

        camera = scene.objects.get("Camera")

        sway_pivot = scene.objects.get("Sway_Pivot")

        if arms_root is None:
            print("AGUARDANDO ARMS_ROOT...")
            return

        if arms_armature is None:
            print("AGUARDANDO ARMATURE DOS BRACOS...")
            return

        if camera is None:
            print("CAMERA ORIGINAL NAO ENCONTRADA!")
            return

        if sway_pivot is None:
            print("AGUARDANDO SWAY_PIVOT...")
            return

        # VINCULAR SWAY PIVOT A CAMERA

        if sway_pivot.parent != camera:

            sway_pivot.setParent(camera, False)

        sway_pivot.localPosition = (0, 0, 0)

        sway_pivot.localOrientation = Matrix.Identity(3)

        data["sway_pivot"] = sway_pivot

        # OCULTAR BRACOS ATE UMA ARMA SER EQUIPADA

        arms_root.setVisible(False, True)

        # VINCULAR BRACOS AO SWAY PIVOT

        if arms_root.parent != sway_pivot:

            arms_root.setParent(sway_pivot, False)

        # TRANSFORMACAO INICIAL DOS BRACOS

        arms_root.localPosition = (0, 0, 0)

        arms_root.localOrientation = Matrix.Rotation(math.pi, 3, 'Z')

        # DIAGNOSTICO

        print("===== TRANSFORMACAO DOS BRACOS =====")
        print("PARENT:", arms_root.parent.name)
        print("LOCAL POSITION:", arms_root.localPosition)
        print("LOCAL ORIENTATION:", arms_root.localOrientation)
        print("WORLD POSITION:", arms_root.worldPosition)
        print("WORLD ORIENTATION:", arms_root.worldOrientation)
        print("CAMERA POSITION:", camera.worldPosition)
        print("CAMERA ORIENTATION:", camera.worldOrientation)
        print("SWAY PIVOT:", sway_pivot.name)

        data["arms_root"] = arms_root
        data["arms_armature"] = arms_armature
        data["arms_camera"] = camera

        data["arms_initialized"] = True

        print("BRACOS INICIALIZADOS E VINCULADOS AO SWAY PIVOT!")



    # ==============================================
    # TROCAR ARMAS PELOS SLOTS 1 E 2
    # ==============================================

    keyboard = logic.keyboard
    JUST_ACTIVATED = logic.KX_INPUT_JUST_ACTIVATED

    slot_1_pressed = (
        JUST_ACTIVATED in keyboard.inputs[bge.events.ONEKEY].queue
    )

    slot_2_pressed = (
        JUST_ACTIVATED in keyboard.inputs[bge.events.TWOKEY].queue
    )

    for pressed, slot in (
        (slot_1_pressed, "primary"),
        (slot_2_pressed, "secondary")
    ):

        if not pressed:
            continue

        target_weapon = weapon_inventory.get_slot_weapon(slot)
        previous_weapon = weapon_inventory.get_equipped()

        if target_weapon is None or target_weapon == previous_weapon:
            break

        if weapon_inventory.equip_weapon(target_weapon):

            deactivate_weapon(data, previous_weapon)

            print("TROCA DE ARMA:", previous_weapon, "->", target_weapon)

        break

    equipped_weapon = weapon_inventory.get_equipped()









    equipped_weapon = weapon_inventory.get_equipped()

    if equipped_weapon is None:
        return


    # ==============================================
    # 1. CARREGAR CONFIGURACAO
    # ==============================================

    config_key = equipped_weapon + "_config"
    config_loaded_key = equipped_weapon + "_config_loaded"

    # BUSCAR DEFINICAO DA ARMA

    definition = weapon_registry.get_definition(
        equipped_weapon
    )

    if definition is None:

        print("ARMA NAO CADASTRADA NO REGISTRY:", equipped_weapon)
        return

    # CARREGAR CONFIGURACAO

    if not data.get(config_loaded_key, False):

        weapon_folder = definition.get("config_dir")

        if not weapon_folder:

            print("CONFIG_DIR NAO DEFINIDO:", equipped_weapon)
            return

        config = weapon_base.load_weapon_config(
            logic.expandPath(weapon_folder)
        )

        if config is None:
            return

        data[config_key] = config
        data[config_loaded_key] = True

        print("CONFIGURACAO ARMAZENADA!")
        print("ARMA:", config.get("WEAPON", "name"))
        print("CAPACIDADE:", config.getint("AMMO", "magazine_capacity"))
        print("DANO:", config.getfloat("DAMAGE", "base_damage"))

    config = data[config_key]




    # ==============================================
    # 2. CARREGAR VIEWMODEL
    # ==============================================

    scene = logic.getCurrentScene()

    root_name = config.get("WEAPON", "root")
    armature_name = config.get("WEAPON", "armature")
    mesh_name = config.get("WEAPON", "mesh")
    muzzle_name = config.get("WEAPON", "muzzle_point")

    root = scene.objects.get(root_name)
    armature = scene.objects.get(armature_name)
    mesh = scene.objects.get(mesh_name)
    muzzle = data.get(equipped_weapon + "_muzzle")

    if muzzle is None and armature is not None:

        muzzle = get_muzzle_point(armature, muzzle_name)

        if muzzle is None:

            print("AVISO: MUZZLE_POINT NAO ESTA NOS FILHOS DA ARMA:", equipped_weapon)

            muzzle = scene.objects.get(muzzle_name)

    load_key = equipped_weapon + "_viewmodel_load_requested"

    if root is None or armature is None or mesh is None:

        if not data.get(load_key, False):

            viewmodel_file = logic.expandPath(
                definition["viewmodel_file"]
            )

            try:

                print("CARREGANDO VIEWMODEL:", equipped_weapon)

                logic.LibLoad(
                    viewmodel_file,
                    "Scene",
                    load_actions=True,
                    verbose=True
                )

                data[load_key] = True

            except Exception as erro:

                print("ERRO AO CARREGAR VIEWMODEL:", erro)
                return



        diag_key = equipped_weapon + "_viewmodel_diag"

        if not data.get(diag_key, False):

            data[diag_key] = True

            print("===== DIAGNOSTICO VIEWMODEL =====")

            for nome in (root_name, armature_name, mesh_name):
                print(
                    nome,
                    "| ativo:", scene.objects.get(nome) is not None,
                    "| inativo:", scene.objectsInactive.get(nome) is not None
                )

        return
    
    # OBJETOS DO VIEWMODEL ENCONTRADOS



    data[equipped_weapon + "_weapon_root"] = root
    data[equipped_weapon + "_armature"] = armature
    data[equipped_weapon + "_mesh"] = mesh
    data[equipped_weapon + "_muzzle"] = muzzle
    

    # ==============================================
    # ALTERNAR VISIBILIDADE ENTRE OS VIEWMODELS
    # ==============================================

    active_viewmodel = data.get("active_viewmodel_weapon")

    if active_viewmodel != equipped_weapon:

        # OCULTAR A ARMA ANTERIOR

        if active_viewmodel is not None:

            previous_config = data.get(
                active_viewmodel + "_config"
            )

            if previous_config is not None:

                set_weapon_viewmodel_visible(
                    active_viewmodel,
                    False,
                    previous_config
                )

        # MOSTRAR A NOVA ARMA

        set_weapon_viewmodel_visible(
            equipped_weapon,
            True,
            config
        )

        set_arms_visible(True)

        data["active_viewmodel_weapon"] = equipped_weapon

        print("VIEWMODEL ALTERNADO:", equipped_weapon)





        # ==============================================
        # ANIMACAO DE SAQUE AO TROCAR DE ARMA
        # ==============================================

        init_key = equipped_weapon + "_test_initialized"

        if data.get(init_key, False):

            previous_armature = data.get(
                active_viewmodel + "_armature"
            ) if active_viewmodel is not None else None

            arms_armature = data.get("arms_armature")

            # PARAR ANIMACOES DA ARMA ANTERIOR

            if previous_armature is not None:

                stop_weapon_and_arms_animation(
                    previous_armature,
                    arms_armature
                )

            # PARAR ANIMACOES DA NOVA ARMA

            armature.stopAction(0)
            armature.stopAction(1)

            # MARCAR SAQUE COMO ATIVO

            data[equipped_weapon + "_draw_active"] = True

            # EXECUTAR DRAW DA ARMA E DOS BRACOS

            weapon_base.play_weapon_animation(
                armature,
                config,
                "draw"
            )

            print("DRAW DA TROCA SOLICITADO:", equipped_weapon)















     # ==============================================
    # 2. INICIALIZAR AUDIO
    # ==============================================

    audio_key = equipped_weapon + "_audio_initialized"

    if not data.get(audio_key, False):

        audio_path = logic.expandPath(
            definition["audio_path"]
        )

        if weapon_audio.initialize(config, audio_path, equipped_weapon):

            data[audio_key] = True

            print("AUDIO INICIALIZADO:", equipped_weapon)
       # ==============================================
    # 3. INICIALIZAR MODO E TEMPORIZADORES
    # ==============================================

    fire_mode_key = equipped_weapon + "_fire_mode"
    next_shot_key = equipped_weapon + "_next_shot_time"
    semi_pending_key = equipped_weapon + "_semi_pending"
    burst_remaining_key = equipped_weapon + "_burst_remaining"
    next_burst_key = equipped_weapon + "_next_burst_time"
    next_burst_allowed_key = equipped_weapon + "_next_burst_allowed_time"

    if fire_mode_key not in data:

        data[fire_mode_key] = config.get(
            "FIRING",
            "default_mode"
        )

        print(
            "MODO DE DISPARO:",
            data[fire_mode_key]
        )

    if next_shot_key not in data:
        data[next_shot_key] = 0.0

    if semi_pending_key not in data:
        data[semi_pending_key] = False

    if burst_remaining_key not in data:
        data[burst_remaining_key] = 0

    if next_burst_key not in data:
        data[next_burst_key] = 0.0

    if next_burst_allowed_key not in data:
        data[next_burst_allowed_key] = 0.0

    # ==============================================
    # 4. RECUPERAR MUNICAO DO INVENTARIO
    # ==============================================

    ammo = weapon_inventory.get_ammo(equipped_weapon)

    if ammo is None:

        print(
            "ERRO: ARMA EQUIPADA SEM MUNICACAO NO INVENTARIO:",
            equipped_weapon
        )

        return

    data[equipped_weapon + "_ammo"] = ammo
    data[equipped_weapon + "_ammo_initialized"] = True

    

    # ==============================================
    # INICIALIZAR VIEWMODEL
    # ==============================================

    init_key = equipped_weapon + "_test_initialized"

    if not data.get(init_key, False):

        print("INICIALIZANDO VIEWMODEL:", equipped_weapon)

        scene = logic.getCurrentScene()

        # RECUPERAR REFERENCIAS DO CARREGADOR

        armature = data.get(
            equipped_weapon + "_armature"
        )

        weapon_root = data.get(
            equipped_weapon + "_weapon_root"
        )

        mesh = data.get(
            equipped_weapon + "_mesh"
        )
        muzzle = data.get(
            equipped_weapon + "_muzzle"
        )
        camera = scene.objects.get("Camera")
        sway_pivot = data.get("sway_pivot")

        # VERIFICAR OBJETOS

        if armature is None:
            print("AGUARDANDO ARMATURE:", equipped_weapon)
            return

        if weapon_root is None:
            print("AGUARDANDO WEAPON ROOT:", equipped_weapon)
            return

        if mesh is None:
            print("AGUARDANDO MESH:", equipped_weapon)
            return

        if camera is None:
            print("CAMERA ORIGINAL NAO ENCONTRADA!")
            return

        if sway_pivot is None:
            print("SWAY PIVOT NAO INICIALIZADO!")
            return

        # TORNAR VIEWMODEL VISIVEL

        set_weapon_viewmodel_visible(equipped_weapon, True, config)
        set_arms_visible(True)

        print("VIEWMODEL VISIVEL:", equipped_weapon)

        # VINCULAR AO SWAY PIVOT

        print("DIAG ANTES | parent:", weapon_root.parent,
              "| sway_initialized:", weapon_root.get("sway_initialized", False),
              "| rot (graus):",
              [round(math.degrees(a), 1) for a in weapon_root.localOrientation.to_euler()])

        if weapon_root.parent != sway_pivot:

            weapon_root.setParent(sway_pivot, False)

        weapon_root.localPosition = (0.0, 0.0, 0.0)

        weapon_root.localOrientation = Matrix.Rotation(math.pi, 3, 'Z')

        print("DIAG DEPOIS | rot (graus):",
              [round(math.degrees(a), 1) for a in weapon_root.localOrientation.to_euler()],
              "| sway base (graus):",
              [round(math.degrees(weapon_root.get(k, 0.0)), 1)
               for k in ("sway_base_rx", "sway_base_ry", "sway_base_rz")])

        print("PARENT DA ARMA:", weapon_root.parent.name)

        # GUARDAR REFERENCIAS

        data[equipped_weapon + "_camera"] = camera
        data[equipped_weapon + "_muzzle"] = muzzle

        # COMPATIBILIDADE COM O SISTEMA ANTIGO DA GLOCK
#########################pendencia de compatibilidade com a Glock###################################################################################


        data[init_key] = True

        print("VIEWMODEL INICIALIZADO:", equipped_weapon)






        # ==============================================
    # SAQUE AUTOMATICO INICIAL
    # ==============================================

    draw_started_key = equipped_weapon + "_draw_started"
    draw_active_key = equipped_weapon + "_draw_active"

    if not data.get(draw_started_key, False):

        data[draw_started_key] = True
        data[draw_active_key] = True

        weapon_base.play_weapon_animation(
            armature,
            config,
            "draw"
        )


        

            


    # ==============================================
    # 7. RECUPERAR REFERENCIAS
    # ==============================================
        armature = data.get(equipped_weapon + "_armature")
        ammo = data.get(equipped_weapon + "_ammo")

        if armature is None or ammo is None:
            print("REFERENCIAS DA ARMA NAO ENCONTRADAS:", equipped_weapon)
            return
   

    # ==============================================
    # 8. ATUALIZAR AUDIO DAS ANIMACOES
    # ==============================================

    audio_key = equipped_weapon + "_audio_initialized"

    if data.get(audio_key, False):

        weapon_audio.update_animation(armature, config, equipped_weapon)

    # ==============================================
    # 8.1 ATUALIZAR SISTEMAS VISUAIS E FISICOS
    # ==============================================

    spread_dt = min(logic.getFrameTime(), 0.05)

    # EFEITOS VISUAIS

    weapon_effects.main()

    # MOVIMENTACAO DOS TRACERS

    weapon_tracer.main()

    # SPREAD

    weapon_spread.update(
        config,
        spread_dt,
        data.get("weapon_spread_state", "idle")
    )

    # RECOIL

    weapon_recoil.update(config, spread_dt)

    # ==============================================
    # 9. VERIFICAR TERMINO DO SAQUE
    # ==============================================

    draw_active_key = equipped_weapon + "_draw_active"

    if data.get(draw_active_key, False):

        if not armature.isPlayingAction(0):

            data[draw_active_key] = False

            print("SAQUE CONCLUIDO:", equipped_weapon)

            # INICIAR IDLE APOS O SAQUE
            weapon_base.play_weapon_animation(
                armature,
                config,
                "idle"
            )

            # ARMA TOTALMENTE VAZIA (0/0) SACADA: A POSE DE ARMA VAZIA
            # SO APARECE QUANDO O JOGADOR ATIRAR.

            data[equipped_weapon + "_empty_pose_needed"] = (
                ammo["magazine"] <= 0
                and ammo["reserve"] <= 0
                and config.getboolean(
                    "BEHAVIOR",
                    "hold_empty_animation_last_frame",
                    fallback=True
                )
                and config.has_option("ANIMATIONS", "shoot_empty")
            )

            # ARMA SACADA COM O CARREGADOR VAZIO (EX.: TROCA NO MEIO DA RECARGA)

            if ammo["magazine"] <= 0 and ammo["reserve"] > 0:

                data[equipped_weapon + "_auto_reload_pending"] = True

           
            g = lambda m: [round(math.degrees(a), 1) for a in m.to_euler()]

            diag_root = data.get(equipped_weapon + "_weapon_root")
            diag_cam = data.get(equipped_weapon + "_camera")
            diag_pivot = data.get("sway_pivot")

            if diag_root is not None and diag_cam is not None and diag_pivot is not None:

                print("===== DIAG ORIENTACAO (graus) =====")
                print("CAMERA   local:", g(diag_cam.localOrientation), "| mundo:", g(diag_cam.worldOrientation))
                print("PIVOT    local:", g(diag_pivot.localOrientation), "| mundo:", g(diag_pivot.worldOrientation), "| pai:", diag_pivot.parent)
                print("ROOT     local:", g(diag_root.localOrientation), "| mundo:", g(diag_root.worldOrientation))
                print("SWAY base:", [round(math.degrees(diag_root.get(k, 0.0)), 1) for k in ("sway_base_rx", "sway_base_ry", "sway_base_rz")],
                      "| pitch:", round(diag_root.get("sway_pitch", 0.0), 3),
                      "| roll:", round(diag_root.get("sway_roll", 0.0), 3))
                r2 = lambda v: [round(c, 2) for c in v]

                print("CAMERA ATIVA:", bge.logic.getCurrentScene().active_camera)
                print("CAMERA frente (-Z local):", r2(diag_cam.getAxisVect((0.0, 0.0, -1.0))))
                print("CAMERA cima   (+Y local):", r2(diag_cam.getAxisVect((0.0, 1.0, 0.0))))
                print("ROOT eixo X no mundo:", r2(diag_root.getAxisVect((1.0, 0.0, 0.0))))
                print("ROOT eixo Y no mundo:", r2(diag_root.getAxisVect((0.0, 1.0, 0.0))))
                print("ROOT eixo Z no mundo:", r2(diag_root.getAxisVect((0.0, 0.0, 1.0))))

                diag_muzzle = data.get(equipped_weapon + "_muzzle")

                if diag_muzzle is not None:

                    cano = diag_muzzle.worldPosition - diag_root.worldPosition

                    if cano.length > 0.0001:

                        cano.normalize()

                        print("CANO (muzzle - root) no mundo:", r2(cano))

                        print(
                            "ANGULO cano x frente da camera (graus):",
                            round(math.degrees(cano.angle(diag_cam.getAxisVect((0.0, 0.0, -1.0)))), 1)
                        )
    # ==============================================
    # 10. ATUALIZAR RECARGA
    # ==============================================

    weapon_base.update_reload(
        armature,
        ammo,
        config,
        data,
        equipped_weapon
)

    # ==============================================
    # 11. MANTER ULTIMO FRAME DE SHOOT_EMPTY
    # ==============================================

    if ammo.get("empty_hold_pending", False):

    should_hold = config.getboolean(
        "BEHAVIOR",
        "hold_empty_animation_last_frame",
        fallback=True
    )

    if (
        should_hold
        and config.has_option("ANIMATIONS", "shoot_empty")
        and not armature.isPlayingAction(0)
    ):

        weapon_base.hold_weapon_animation_last_frame(
            armature,
            config,
            "shoot_empty",
            layer=0
        )

        ammo["empty_hold_pending"] = False
        ammo["empty_hold_active"] = True

        print("ARMA MANTIDA NO ULTIMO FRAME DE SHOOT_EMPTY!")

    elif not should_hold:

        ammo["empty_hold_pending"] = False
        ammo["empty_hold_active"] = False

    # ==============================================
    # 13. DETECTAR ENTRADAS
    # ==============================================

    keyboard = logic.keyboard
    mouse = logic.mouse

    JUST_ACTIVATED = logic.KX_INPUT_JUST_ACTIVATED

    mouse1_just_activated = (
        JUST_ACTIVATED in mouse.inputs[
            bge.events.LEFTMOUSE
        ].queue
    )
    mouse1_active = (
        mouse.events[bge.events.LEFTMOUSE]
        == logic.KX_INPUT_ACTIVE
    )
    e_just_activated = (
        JUST_ACTIVATED in keyboard.inputs[
            bge.events.EKEY
        ].queue
    )



    g_just_activated = (
        JUST_ACTIVATED in keyboard.inputs[
            bge.events.GKEY
        ].queue
    )

    mouse2_just_activated = (
        JUST_ACTIVATED in mouse.inputs[
            bge.events.RIGHTMOUSE
        ].queue
    )

    # ==============================================
    # 14. MOUSE2 - ALTERNAR MODO
    # ==============================================

    dropped_key = equipped_weapon + "_dropped"
    fire_mode_key = equipped_weapon + "_fire_mode"
    burst_remaining_key = equipped_weapon + "_burst_remaining"
    semi_pending_key = equipped_weapon + "_semi_pending"

    if (
        mouse2_just_activated
        and not data.get(dropped_key, False)
    ):

        available_modes = [
            mode.strip()
            for mode in config.get(
                "FIRING",
                "available_modes"
            ).split(",")
        ]

        current_mode = data[fire_mode_key]

        if current_mode in available_modes and available_modes:

            current_index = available_modes.index(
                current_mode
            )

            next_index = (
                current_index + 1
            ) % len(available_modes)

            data[fire_mode_key] = available_modes[
                next_index
            ]

            data[burst_remaining_key] = 0
            data[semi_pending_key] = False

            print(
                "MODO DE DISPARO:",
                equipped_weapon,
                data[fire_mode_key]
            )

    # ==============================================
    # 15. F - INSPECT
    # ==============================================

    dropped_key = equipped_weapon + "_dropped"
    auto_reload_key = equipped_weapon + "_auto_reload_pending"
    draw_active_key = equipped_weapon + "_draw_active"
    reload_active_key = equipped_weapon + "_reload_active"

    if (
        JUST_ACTIVATED in keyboard.inputs[bge.events.FKEY].queue
        and not data.get(dropped_key, False)
    ):

        if (
            not data.get(reload_active_key, False)
            and not data.get(auto_reload_key, False)
            and not data.get(draw_active_key, False)
            and not ammo.get("empty_hold_active", False)
        ):

            weapon_base.play_weapon_animation(
                armature,
                config,
                "inspect",
                layer=1,
                blendin=5
            )

        else:

            print("INSPECAO BLOQUEADA: ARMA EM ACAO!")

    # ==============================================
    # 16. SOLTAR ARMA EQUIPADA
    # ==============================================

    dropped_key = equipped_weapon + "_dropped"
    draw_active_key = equipped_weapon + "_draw_active"
    reload_active_key = equipped_weapon + "_reload_active"
    ammo_initialized_key = equipped_weapon + "_ammo_initialized"
    ammo_key = equipped_weapon + "_ammo"
    burst_remaining_key = equipped_weapon + "_burst_remaining"
    semi_pending_key = equipped_weapon + "_semi_pending"
    camera_key = equipped_weapon + "_camera"

    if (
        g_just_activated
        and not data.get(dropped_key, False)
        and not data.get(reload_active_key, False)
    ):

        dropped_weapon = weapon_world.drop(
            data.get(camera_key),
            ammo,
            equipped_weapon
        )

        if dropped_weapon is not None:

            weapon_inventory.release_weapon(equipped_weapon)

            weapon_inventory.equip_next_available()

            data[ammo_initialized_key] = False
            data.pop(ammo_key, None)

            data[dropped_key] = True

            data[draw_active_key] = False
            data[burst_remaining_key] = 0
            data[semi_pending_key] = False

            # CANCELAR ANIMACOES E POSES

            stop_weapon_and_arms_animation(
                armature,
                data.get("arms_armature")
            )

            ammo["empty_hold_pending"] = False
            ammo["empty_hold_active"] = False

            # OCULTAR VIEWMODEL E BRACOS

            set_weapon_viewmodel_visible(
                equipped_weapon,
                False,
                config
            )

            set_arms_visible(False)

            print("ARMA SOLTA! VIEWMODEL OCULTADO:", equipped_weapon)

    elif data.get(draw_active_key, False):

        pass

    elif data.get(dropped_key, False):

        pass

    else:
        auto_reload_key = equipped_weapon + "_auto_reload_pending"
        reload_active_key = equipped_weapon + "_reload_active"
        burst_remaining_key = equipped_weapon + "_burst_remaining"
        semi_pending_key = equipped_weapon + "_semi_pending"




        # ==========================================
        # 17. R - RELOAD MANUAL
        # ==========================================
        if JUST_ACTIVATED in keyboard.inputs[bge.events.RKEY].queue:

            can_start_manual_reload = (
                not data.get(auto_reload_key, False)
                and not data.get(reload_active_key, False)
                and ammo["magazine"] < ammo["magazine_capacity"]
                and ammo["reserve"] > 0
            )

            if can_start_manual_reload:

                data[burst_remaining_key] = 0
                data[semi_pending_key] = False

                # R interrompe o hold de arma vazia para iniciar reload.
                if (
                    ammo.get("empty_hold_pending", False)
                    or ammo.get("empty_hold_active", False)
                ):
                    armature.stopAction(0)
                    ammo["empty_hold_pending"] = False
                    ammo["empty_hold_active"] = False

                weapon_base.start_reload(
                    armature,
                    config,
                    ammo,
                    data,
                    equipped_weapon
                )
        # ==========================================
        # 18. INICIAR BURST
        # ==========================================

        fire_mode_key = equipped_weapon + "_fire_mode"
        burst_remaining_key = equipped_weapon + "_burst_remaining"
        next_burst_allowed_key = equipped_weapon + "_next_burst_allowed_time"
        next_burst_time_key = equipped_weapon + "_next_burst_time"
        reload_active_key = equipped_weapon + "_reload_active"
        auto_reload_key = equipped_weapon + "_auto_reload_pending"

        if (
            data[fire_mode_key] == "Burst"
            and mouse1_just_activated
            and data[burst_remaining_key] == 0
            and now >= data[next_burst_allowed_key]
            and not data.get(reload_active_key, False)
            and not data.get(auto_reload_key, False)
            and not ammo.get("empty_hold_pending", False)
            and not ammo.get("empty_hold_active", False)
        ):

            data[burst_remaining_key] = config.getint(
                "FIRING",
                "burst_count"
            )

            data[next_burst_time_key] = now

            print(
                "BURST INICIADO:",
                data[burst_remaining_key],
                "TIROS"
            )
        # ==========================================
        # 19. VERIFICAR SE PODE DISPARAR
        # ==========================================

        reload_active_key = equipped_weapon + "_reload_active"
        auto_reload_key = equipped_weapon + "_auto_reload_pending"
        draw_active_key = equipped_weapon + "_draw_active"
        fire_mode_key = equipped_weapon + "_fire_mode"
        next_shot_time_key = equipped_weapon + "_next_shot_time"
        audio_initialized_key = equipped_weapon + "_audio_initialized"

        # ARMA 0/0 REEQUIPADA: NO PRIMEIRO DISPARO, IR DIRETO PARA O
        # ULTIMO FRAME DE SHOOT_EMPTY (SEM REPETIR A ANIMACAO).

        empty_pose_key = equipped_weapon + "_empty_pose_needed"

        if (
            data.get(empty_pose_key, False)
            and mouse1_just_activated
            and ammo["magazine"] <= 0
            and ammo["reserve"] <= 0
            and not ammo.get("empty_hold_pending", False)
            and not ammo.get("empty_hold_active", False)
            and not data.get(reload_active_key, False)
            and not data.get(draw_active_key, False)
            and not data.get(auto_reload_key, False)
            and now >= data[next_shot_time_key]
        ):

            data[empty_pose_key] = False

            armature.stopAction(1)

            weapon_base.hold_weapon_animation_last_frame(
                armature,
                config,
                "shoot_empty",
                layer=0
            )

            ammo["empty_hold_active"] = True

            if data.get(audio_initialized_key, False):
                weapon_audio.play_empty(equipped_weapon)

            fire_rate = config.getfloat("FIRING", "fire_rate")
            shot_interval = 60.0 / fire_rate if fire_rate > 0 else 0.15
            data[next_shot_time_key] = now + shot_interval

        can_fire = (
            not data.get(reload_active_key, False)
            and not data.get(auto_reload_key, False)
            and not data.get(draw_active_key, False)
            and not ammo.get("empty_hold_pending", False)
            and not ammo.get("empty_hold_active", False)
        )

        # Clique em arma totalmente vazia: apenas som,
        # sem disparo ou efeitos.
        # O intervalo usa o fire_rate configurado para o modo Semi.

        if (
            data[fire_mode_key] == "Semi"
            and mouse1_just_activated
            and ammo["magazine"] == 0
            and ammo["reserve"] == 0
            and ammo.get("empty_hold_active", False)
            and not ammo.get("empty_hold_pending", False)
            and not data.get(reload_active_key, False)
            and not data.get(draw_active_key, False)
            and not data.get(auto_reload_key, False)
            and now >= data[next_shot_time_key]
        ):
            if data.get(audio_initialized_key, False):
                weapon_audio.play_empty(equipped_weapon)

            fire_rate = config.getfloat("FIRING", "fire_rate")
            shot_interval = 60.0 / fire_rate if fire_rate > 0 else 0.15
            data[next_shot_time_key] = now + shot_interval



        # ==========================================
        # MODO AUTO
        # ==========================================
        fire_mode_key = equipped_weapon + "_fire_mode"
        semi_pending_key = equipped_weapon + "_semi_pending"
        next_shot_key = equipped_weapon + "_next_shot_time"
        audio_key = equipped_weapon + "_audio_initialized"
        auto_reload_key = equipped_weapon + "_auto_reload_pending"
        muzzle_key = equipped_weapon + "_muzzle"
        if data[fire_mode_key] == "Auto" and can_fire:

            if mouse1_active and now >= data[next_shot_key]:

                armature.stopAction(1)

                magazine_before = ammo["magazine"]

                fired = weapon_base.fire_weapon(
                    armature,
                    config,
                    ammo
                )

                if fired:

                    if data.get(audio_key, False):
                        weapon_audio.play_fire(ammo, magazine_before, equipped_weapon)

                    muzzle_point = data.get(muzzle_key)

                    if muzzle_point is not None:
                        weapon_effects.start_muzzle(muzzle_point)

                    weapon_spread.add_shot(config)
                    weapon_recoil.trigger(config)
                    weapon_raycast.fire_raycast(data.get(equipped_weapon + "_muzzle"))

                    fire_rate = config.getfloat("FIRING", "fire_rate")

                    if fire_rate > 0:
                        shot_interval = 60.0 / fire_rate
                    else:
                        shot_interval = 0.15

                    data[next_shot_key] = now + shot_interval

                    if ammo["magazine"] == 0 and ammo["reserve"] > 0:
                        data[auto_reload_key] = True
                        print("RECARGA AUTOMATICA AGENDADA:", equipped_weapon)
        # ==========================================
        # 20. MODO SEMI
        # ==========================================

        if data[fire_mode_key] == "Semi" and can_fire:

            if (
                mouse1_just_activated
                and now >= data[next_shot_key]
            ):

                armature.stopAction(1)

                magazine_before = ammo["magazine"]

                fired = weapon_base.fire_weapon(
                    armature,
                    config,
                    ammo
                )

                if fired:

                    if data.get(audio_key, False):
                        weapon_audio.play_fire(
                            ammo,
                            magazine_before,
                            equipped_weapon
                        )

                    muzzle_point = data.get(muzzle_key)

                    if muzzle_point is not None:
                        weapon_effects.start_muzzle(muzzle_point)

                    weapon_spread.add_shot(config)
                    weapon_recoil.trigger(config)

                    weapon_raycast.fire_raycast(
                        data.get(muzzle_key)
                    )

                    fire_rate = config.getfloat(
                        "FIRING",
                        "fire_rate"
                    )

                    shot_interval = (
                        60.0 / fire_rate
                        if fire_rate > 0
                        else 0.15
                    )

                    data[next_shot_key] = now + shot_interval

                    if (
                        ammo["magazine"] == 0
                        and ammo["reserve"] > 0
                    ):

                        data[auto_reload_key] = True
                        print(
                            "RECARGA AUTOMATICA AGENDADA:",
                            equipped_weapon
                        )

                elif (
                    ammo["magazine"] == 0
                    and ammo["reserve"] == 0
                    and not ammo.get("empty_hold_pending", False)
                ):

                    if data.get(audio_key, False):
                        weapon_audio.play_empty(equipped_weapon)

         # ==========================================
        # 21. MODO BURST
        # ==========================================

        elif (
            data[fire_mode_key] == "Burst"
            and data[burst_remaining_key] > 0
            and can_fire
        ):

            if now >= data[next_burst_key]:

                armature.stopAction(1)

                magazine_before = ammo["magazine"]

                fired = weapon_base.fire_weapon(
                    armature,
                    config,
                    ammo
                )

                if fired:

                    # AUDIO DO DISPARO

                    if data.get(audio_key, False):

                        weapon_audio.play_fire(ammo, magazine_before, equipped_weapon)

                    # MUZZLE FLASH

                    muzzle_point = data.get(muzzle_key)

                    if muzzle_point is not None:

                        weapon_effects.start_muzzle(
                            muzzle_point
                        )

                    # ACUMULAR SPREAD

                    weapon_spread.add_shot(config)

                    # ACIONAR RECOIL

                    weapon_recoil.trigger(config)

                    # RAYCAST E TRACER

                    weapon_raycast.fire_raycast(data.get(equipped_weapon + "_muzzle"))

                    # DIMINUIR TIROS RESTANTES

                    data[burst_remaining_key] -= 1

                    burst_interval = config.getfloat(
                        "FIRING",
                        "burst_interval"
                    )

                    data[next_burst_key] = (
                        now + burst_interval
                    )

                    print(
                        "BURST:",
                        equipped_weapon,
                        data[burst_remaining_key],
                        "TIROS RESTANTES"
                    )

                    if data[burst_remaining_key] == 0:

                        burst_cooldown = config.getfloat(
                            "FIRING",
                            "burst_cooldown"
                        )

                        data[next_burst_allowed_key] = (
                            now + burst_cooldown
                        )

                        print(
                            "BURST FINALIZADO! PROXIMA SEQUENCIA EM:",
                            burst_cooldown,
                            "SEGUNDOS"
                        )

                    if ammo["magazine"] == 0:

                        data[burst_remaining_key] = 0

                        if ammo["reserve"] > 0:

                            data[auto_reload_key] = True

                            print(
                                "RECARGA AUTOMATICA AGENDADA:",
                                equipped_weapon
                            )

                else:

                    data[burst_remaining_key] = 0

# ==================================================
# EXECUTAR SISTEMA
# ==================================================

main()
