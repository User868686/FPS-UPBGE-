
import bge
import random
import math

from mathutils import Vector, Matrix


# ============================================================
# CONFIGURACOES
# ============================================================

PARTICLES_PATH = "//Assets/Effects/Particles.blend"
PARTICLES_SCENE = "Scene"

MUZZLE_NAME = "Muzzle"
FLASH_NAME = "ImpactFlash"
SMOKE_NAME = "ImpactSmoke"
PARTICLE_NAME = "ParticleObject"

PARTICLE_COUNT = 5

MAX_DT = 0.05


# MUZZLE: 16 colunas x 1 linha

MUZZLE_COLUMNS = 16
MUZZLE_ROWS = 1
MUZZLE_TOTAL_FRAMES = 16
MUZZLE_FRAME_DURATION = 0.03


# FLASH: 10 colunas x 5 linhas

FLASH_COLUMNS = 10
FLASH_ROWS = 5
FLASH_TOTAL_FRAMES = 50
FLASH_FRAME_DURATION = 0.015


# FUMACA: 6 colunas x 5 linhas

SMOKE_COLUMNS = 6
SMOKE_ROWS = 5
SMOKE_TOTAL_FRAMES = 30
SMOKE_FRAME_DURATION = 0.04


# Movimento da fumaca

SMOKE_DISTANCE = 0.15
SMOKE_EXPANSION = 0.8
SMOKE_SURFACE_OFFSET = 0.02


# Particulas

PARTICLE_MIN_LIFETIME = 0.20
PARTICLE_MAX_LIFETIME = 0.35

PARTICLE_MIN_SPEED = 2.0
PARTICLE_MAX_SPEED = 4.0

PARTICLE_DRAG = 2.0
PARTICLE_GRAVITY = 3.0
PARTICLE_ROTATION_SPEED = 5.0

PARTICLE_SURFACE_OFFSET = 0.025


# Dispersao das particulas

PARTICLE_MIN_ELEVATION = 0.75
PARTICLE_MAX_ELEVATION = 1.0


# ============================================================
# ESTADO GLOBAL
# ============================================================

initialized = False

library_requested = False
library_handle = None

scene = None

muzzle = None
flash = None
smoke = None
particle_template = None

muzzle_uv = None
flash_uv = None
smoke_uv = None

particle_pool = []


# MUZZLE

muzzle_active = False
muzzle_frame = 0
muzzle_timer = 0.0


# FLASH

flash_active = False
flash_frame = 0
flash_timer = 0.0


# FUMACA

smoke_active = False
smoke_frame = 0
smoke_timer = 0.0

smoke_start_position = Vector((0, 0, 0))
smoke_normal = Vector((0, 0, 1))

smoke_base_scale = Vector((1, 1, 1))
smoke_start_scale = Vector((1, 1, 1))


# ============================================================
# CARREGAR PARTICLES.BLEND
# ============================================================

def load_particle_library():

    global library_requested
    global library_handle

    if library_requested:
        return True

    try:

        path = bge.logic.expandPath(
            PARTICLES_PATH
        )

        library_handle = bge.logic.LibLoad(
            path,
            PARTICLES_SCENE,
            verbose=True
        )

        library_requested = True

        print("CARREGANDO PARTICLES.BLEND")

        return True

    except Exception as error:

        print(
            "ERRO AO CARREGAR PARTICLES.BLEND:",
            error
        )

        return False


# ============================================================
# SALVAR UV ORIGINAL
# ============================================================

def get_uv_data(obj):

    data = []

    for mesh in obj.meshes:

        material_count = mesh.numMaterials

        for material_id in range(material_count):

            vertex_count = mesh.getVertexArrayLength(
                material_id
            )

            for vertex_id in range(vertex_count):

                vertex = mesh.getVertex(
                    material_id,
                    vertex_id
                )

                uv = vertex.getUV()

                data.append((
                    mesh,
                    material_id,
                    vertex_id,
                    uv[0],
                    uv[1]
                ))

    if not data:

        print(
            "ERRO: NAO FOI POSSIVEL LER UV:",
            obj.name
        )

        return None

    return data


# ============================================================
# ALTERAR QUADRO DO SPRITESHEET
# ============================================================

def set_sprite_frame(uv_data, frame, columns, rows):

    column = frame % columns
    row = frame // columns

    for item in uv_data:

        mesh = item[0]
        material_id = item[1]
        vertex_id = item[2]

        original_u = item[3]
        original_v = item[4]

        local_u = original_u * columns
        local_v = original_v * rows

        new_u = (
            column + local_u
        ) / float(columns)

        new_v = (
            row + local_v
        ) / float(rows)

        vertex = mesh.getVertex(
            material_id,
            vertex_id
        )

        vertex.setUV((new_u, new_v))


# ============================================================
# INICIALIZACAO
# ============================================================

def initialize():

    global initialized
    global scene

    global muzzle
    global flash
    global smoke
    global particle_template

    global muzzle_uv
    global flash_uv
    global smoke_uv

    global particle_pool

    global smoke_base_scale
    global smoke_start_scale

    if initialized:
        return True

    # CARREGAR BIBLIOTECA

    if not load_particle_library():
        return False

    scene = bge.logic.getCurrentScene()

    # PROCURAR TODOS OS OBJETOS NA CAMADA ATIVA

    muzzle = scene.objects.get(
        MUZZLE_NAME
    )

    flash = scene.objects.get(
        FLASH_NAME
    )

    smoke = scene.objects.get(
        SMOKE_NAME
    )

    particle_template = scene.objectsInactive.get(PARTICLE_NAME)

    # VERIFICAR OBJETOS

    if muzzle is None:
        print("AGUARDANDO OBJETO:", MUZZLE_NAME)

    if flash is None:
        print("AGUARDANDO OBJETO:", FLASH_NAME)

    if smoke is None:
        print("AGUARDANDO OBJETO:", SMOKE_NAME)

    if particle_template is None:
        print("AGUARDANDO OBJETO:", PARTICLE_NAME)

    if (
        muzzle is None
        or flash is None
        or smoke is None
        or particle_template is None
    ):

        return False

    # ESCALA ORIGINAL DA FUMACA

    smoke_base_scale = smoke.worldScale.copy()
    smoke_start_scale = smoke_base_scale.copy()

    # SALVAR UV DO MUZZLE

    muzzle_uv = get_uv_data(muzzle)

    if muzzle_uv is None:
        return False

    # SALVAR UV DO FLASH

    flash_uv = get_uv_data(flash)

    if flash_uv is None:
        return False

    # SALVAR UV DA FUMACA

    smoke_uv = get_uv_data(smoke)

    if smoke_uv is None:
        return False

    # ESCONDER OBJETOS ORIGINAIS

    muzzle.visible = False
    flash.visible = False
    smoke.visible = False
    particle_template.visible = False

    # CRIAR CINCO PARTICULAS

    particle_pool = []

    for i in range(PARTICLE_COUNT):

        try:

            particle = scene.addObject(
                particle_template,
                particle_template,
                0
            )

            particle.visible = False

            particle.color = [
                1.0,
                1.0,
                1.0,
                1.0
            ]

            particle["particle_active"] = False

            particle_pool.append(particle)

            print(
                "PARTICULA CRIADA:",
                i + 1
            )

        except Exception as error:

            print(
                "ERRO AO CRIAR PARTICULA:",
                error
            )

            for created in particle_pool:
                created.endObject()

            particle_pool = []

            return False

    initialized = True

    print("SISTEMA DE EFEITOS INICIALIZADO")

    print(
        "TOTAL DE PARTICULAS:",
        len(particle_pool)
    )

    return True


# ============================================================
# INICIAR MUZZLE
# ============================================================

def start_muzzle(muzzle_point):

    global muzzle_active
    global muzzle_frame
    global muzzle_timer

    if not initialized:
        return

    if muzzle is None or muzzle_uv is None:
        return

    if muzzle_point is None:
        return

    # COPIAR POSICAO

    muzzle.worldPosition = (
        muzzle_point.worldPosition.copy()
    )

    # COPIAR ORIENTACAO

        # CORRIGIR ORIENTACAO DO MUZZLE
    correction = Matrix.Rotation(
        -math.pi / 2.0,
        3,
        'X'
    )

    # ROTACAO ALEATORIA EM TORNO DO EIXO DO CANO
    random_rotation = Matrix.Rotation(
        random.uniform(0.0, math.pi * 2.0),
        3,
        'X'
    )

    muzzle.worldOrientation = (
        muzzle_point.worldOrientation *
        correction *
        random_rotation
    )

    # INICIAR ANIMACAO

    muzzle_frame = 0
    muzzle_timer = 0.0

    set_sprite_frame(
        muzzle_uv,
        0,
        MUZZLE_COLUMNS,
        MUZZLE_ROWS
    )

    muzzle.visible = True

    muzzle_active = True


# ============================================================
# ORIENTACAO DA FACE DO EFEITO
# ============================================================

def get_surface_orientation(normal):

    direction = normal.normalized()

    return direction.to_track_quat(
        'Z',
        'Y'
    ).to_matrix()


# ============================================================
# ORIENTAR FUMACA PARA A CAMERA
# ============================================================

def face_camera():

    camera = scene.active_camera

    if camera is None:
        return

    direction = (
        camera.worldPosition - smoke.worldPosition
    )

    if direction.length == 0:
        return

    direction.normalize()

    smoke.worldOrientation = direction.to_track_quat(
        'Z',
        'Y'
    ).to_matrix()


# ============================================================
# INICIAR FLASH
# ============================================================

def start_flash(position, normal):

    global flash_active
    global flash_frame
    global flash_timer

    flash.worldPosition = (
        position + normal * 0.015
    )

    flash.worldOrientation = get_surface_orientation(
        normal
    )

    flash_frame = 0
    flash_timer = 0.0

    set_sprite_frame(
        flash_uv,
        0,
        FLASH_COLUMNS,
        FLASH_ROWS
    )

    flash.visible = True

    flash_active = True


# ============================================================
# INICIAR FUMACA
# ============================================================

def start_smoke(position, normal):

    global smoke_active
    global smoke_frame
    global smoke_timer

    global smoke_start_position
    global smoke_normal
    global smoke_start_scale

    smoke_normal = normal.copy()

    smoke_start_position = (
        position + smoke_normal * SMOKE_SURFACE_OFFSET
    )

    smoke_start_scale = smoke_base_scale.copy()

    smoke.worldScale = smoke_start_scale.copy()

    smoke.worldPosition = smoke_start_position

    face_camera()

    set_sprite_frame(
        smoke_uv,
        0,
        SMOKE_COLUMNS,
        SMOKE_ROWS
    )

    smoke.color = [
        1.0,
        1.0,
        1.0,
        1.0
    ]

    smoke.visible = True

    smoke_frame = 0
    smoke_timer = 0.0

    smoke_active = True


# ============================================================
# DIRECAO ALEATORIA EM CONE
# ============================================================

def random_hemisphere_direction(normal):

    normal = normal.normalized()

    reference = Vector((0, 0, 1))

    if abs(normal.dot(reference)) > 0.95:
        reference = Vector((0, 1, 0))

    tangent = normal.cross(reference).normalized()

    bitangent = normal.cross(tangent).normalized()

    angle = random.uniform(
        0.0,
        math.pi * 2.0
    )

    elevation = random.uniform(
        PARTICLE_MIN_ELEVATION,
        PARTICLE_MAX_ELEVATION
    )

    side = math.sqrt(
        max(0.0, 1.0 - elevation * elevation)
    )

    direction = (
        normal * elevation
        + tangent * (math.cos(angle) * side)
        + bitangent * (math.sin(angle) * side)
    )

    return direction.normalized()


# ============================================================
# INICIAR CINCO PARTICULAS
# ============================================================

def start_particles(position, normal):

    for particle in particle_pool:

        direction = random_hemisphere_direction(
            normal
        )

        speed = random.uniform(
            PARTICLE_MIN_SPEED,
            PARTICLE_MAX_SPEED
        )

        lifetime = random.uniform(
            PARTICLE_MIN_LIFETIME,
            PARTICLE_MAX_LIFETIME
        )

        particle.worldPosition = (
            position + normal * PARTICLE_SURFACE_OFFSET
        )

        particle.worldOrientation = direction.to_track_quat(
            'X',
            'Z'
        ).to_matrix()

        particle.color = [
            1.0,
            1.0,
            1.0,
            1.0
        ]

        particle["particle_active"] = True
        particle["particle_age"] = 0.0
        particle["particle_lifetime"] = lifetime

        particle["particle_velocity_x"] = direction.x * speed
        particle["particle_velocity_y"] = direction.y * speed
        particle["particle_velocity_z"] = direction.z * speed

        particle["particle_rotation"] = random.uniform(
            -PARTICLE_ROTATION_SPEED,
            PARTICLE_ROTATION_SPEED
        )

        particle.visible = True


# ============================================================
# SPAWN: EFEITOS DE IMPACTO
# ============================================================

def spawn(position, normal, hit_object):

    global smoke_active

    if not initialized:

        if not initialize():
            return

    position = Vector(position)
    normal = Vector(normal)

    if normal.length == 0:
        normal = Vector((0, 0, 1))

    normal.normalize()

    # FLASH E PARTICULAS EM QUALQUER SUPERFICIE

    start_flash(position, normal)

    start_particles(position, normal)

    # FUMACA SOMENTE EM OBJETOS CONCRETE

    if hit_object is not None:

        if hit_object.get("concrete", False):

            start_smoke(position, normal)

        else:

            smoke.visible = False
            smoke_active = False

    else:

        smoke.visible = False
        smoke_active = False


# ============================================================
# ATUALIZAR MUZZLE
# ============================================================

def update_muzzle(dt):

    global muzzle_active
    global muzzle_frame
    global muzzle_timer

    if not muzzle_active:
        return

    muzzle_timer += dt

    while muzzle_timer >= MUZZLE_FRAME_DURATION:

        muzzle_timer -= MUZZLE_FRAME_DURATION

        muzzle_frame += 1

        if muzzle_frame >= MUZZLE_TOTAL_FRAMES:

            muzzle.visible = False
            muzzle_active = False

            return

        set_sprite_frame(
            muzzle_uv,
            muzzle_frame,
            MUZZLE_COLUMNS,
            MUZZLE_ROWS
        )


# ============================================================
# ATUALIZAR FLASH
# ============================================================

def update_flash(dt):

    global flash_active
    global flash_frame
    global flash_timer

    if not flash_active:
        return

    flash_timer += dt

    while flash_timer >= FLASH_FRAME_DURATION:

        flash_timer -= FLASH_FRAME_DURATION

        flash_frame += 1

        if flash_frame >= FLASH_TOTAL_FRAMES:

            flash.visible = False
            flash_active = False

            return

        set_sprite_frame(
            flash_uv,
            flash_frame,
            FLASH_COLUMNS,
            FLASH_ROWS
        )


# ============================================================
# ATUALIZAR FUMACA
# ============================================================

def update_smoke(dt):

    global smoke_active
    global smoke_frame
    global smoke_timer

    if not smoke_active:
        return

    smoke_timer += dt

    while smoke_timer >= SMOKE_FRAME_DURATION:

        smoke_timer -= SMOKE_FRAME_DURATION

        smoke_frame += 1

        if smoke_frame >= SMOKE_TOTAL_FRAMES:

            smoke.visible = False
            smoke_active = False

            return

        set_sprite_frame(
            smoke_uv,
            smoke_frame,
            SMOKE_COLUMNS,
            SMOKE_ROWS
        )

    progress = smoke_frame / float(
        SMOKE_TOTAL_FRAMES - 1
    )

    # MOVIMENTO NA DIRECAO DA NORMAL

    outward = (
        smoke_normal * SMOKE_DISTANCE * progress
    )

    smoke.worldPosition = (
        smoke_start_position + outward
    )

    # EXPANSAO

    expansion = 1.0 + SMOKE_EXPANSION * progress

    smoke.worldScale = (
        smoke_start_scale * expansion
    )

    # ORIENTACAO PARA A CAMERA

    face_camera()

    # DESAPARECIMENTO

    alpha = (1.0 - progress) ** 3

    smoke.color = [
        1.0,
        1.0,
        1.0,
        alpha
    ]


# ============================================================
# ATUALIZAR PARTICULAS
# ============================================================

def update_particles(dt):

    for particle in particle_pool:

        if not particle.get("particle_active", False):
            continue

        age = particle["particle_age"] + dt

        lifetime = particle["particle_lifetime"]

        if age >= lifetime:

            particle["particle_active"] = False
            particle.visible = False

            continue

        particle["particle_age"] = age

        vx = particle["particle_velocity_x"]
        vy = particle["particle_velocity_y"]
        vz = particle["particle_velocity_z"]

        # GRAVIDADE

        vz -= PARTICLE_GRAVITY * dt

        # ARRASTO

        drag_factor = max(
            0.0,
            1.0 - PARTICLE_DRAG * dt
        )

        vx *= drag_factor
        vy *= drag_factor
        vz *= drag_factor

        particle["particle_velocity_x"] = vx
        particle["particle_velocity_y"] = vy
        particle["particle_velocity_z"] = vz

        movement = Vector((vx, vy, vz)) * dt

        particle.worldPosition += movement

        # ROTACAO

        rotation_speed = particle["particle_rotation"]

        rotation = Matrix.Rotation(
            rotation_speed * dt,
            3,
            'X'
        )

        particle.worldOrientation = (
            particle.worldOrientation * rotation
        )

        # DESAPARECIMENTO

        progress = age / lifetime

        alpha = (1.0 - progress) ** 3

        particle.color = [
            1.0,
            1.0,
            1.0,
            alpha
        ]


# ============================================================
# MAIN
# ============================================================


# ============================================================
# MAIN
# ============================================================

def main():

    if not initialized:

        if not initialize():
            return

    dt = bge.logic.getFrameTime()

    dt = max(
        0.0,
        min(dt, MAX_DT)
    )

    update_muzzle(dt)
    update_flash(dt)
    update_smoke(dt)
    update_particles(dt)
