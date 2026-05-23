from __future__ import annotations

import ctypes
from dataclasses import dataclass
from pathlib import Path

import glfw
import numpy as np
from OpenGL.GL import (
    GL_ARRAY_BUFFER,
    GL_BLEND,
    GL_CLAMP_TO_EDGE,
    GL_COLOR_BUFFER_BIT,
    GL_COMPILE_STATUS,
    GL_FALSE,
    GL_FLOAT,
    GL_FRAGMENT_SHADER,
    GL_LINEAR,
    GL_LINK_STATUS,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_RGBA,
    GL_SRC_ALPHA,
    GL_STATIC_DRAW,
    GL_TEXTURE_2D,
    GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_MIN_FILTER,
    GL_TEXTURE_WRAP_S,
    GL_TEXTURE_WRAP_T,
    GL_TRIANGLES,
    GL_TRUE,
    GL_UNSIGNED_BYTE,
    GL_VERTEX_SHADER,
    glAttachShader,
    glBindBuffer,
    glBindTexture,
    glBindVertexArray,
    glBlendFunc,
    glBufferData,
    glClear,
    glClearColor,
    glCompileShader,
    glCreateProgram,
    glCreateShader,
    glDeleteBuffers,
    glDeleteProgram,
    glDeleteShader,
    glDeleteTextures,
    glDeleteVertexArrays,
    glDrawArrays,
    glEnable,
    glEnableVertexAttribArray,
    glGenBuffers,
    glGenTextures,
    glGenVertexArrays,
    glGetProgramInfoLog,
    glGetProgramiv,
    glGetShaderInfoLog,
    glGetShaderiv,
    glGetUniformLocation,
    glLinkProgram,
    glShaderSource,
    glTexImage2D,
    glTexParameteri,
    glUniform1i,
    glUniformMatrix4fv,
    glUseProgram,
    glVertexAttribPointer,
    glViewport,
)
from PIL import Image, ImageDraw

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
WORLD_WIDTH = 2400
WINDOW_TITLE = "Mapeamento de Texturas"
PLAYER_SPEED = 320.0

ROOT_DIR = Path(__file__).resolve().parent
ASSETS_DIR = ROOT_DIR / "assets"
GROUND_SOURCE = ASSETS_DIR / "ground.png"
WALL_SOURCE = ASSETS_DIR / "wall.png"

VERTEX_SHADER = """
#version 330 core
layout (location = 0) in vec2 aPos;
layout (location = 1) in vec2 aUV;

uniform mat4 uProjection;
uniform mat4 uModel;

out vec2 vUV;

void main() {
    gl_Position = uProjection * uModel * vec4(aPos, 0.0, 1.0);
    vUV = aUV;
}
"""

FRAGMENT_SHADER = """
#version 330 core
in vec2 vUV;

uniform sampler2D uTexture;

out vec4 FragColor;

void main() {
    vec4 texel = texture(uTexture, vUV);
    if (texel.a < 0.03) {
        discard;
    }
    FragColor = texel;
}
"""


@dataclass
class Texture:
    tex_id: int
    width: int
    height: int


@dataclass
class SceneLayer:
    texture: Texture
    y: float
    parallax: float


@dataclass
class Player:
    texture: Texture
    x: float
    y: float
    width: float
    height: float
    facing_left: bool = False


def create_player(path: Path) -> None:
    image = Image.new("RGBA", (128, 96), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    fur = (232, 142, 55, 255)
    fur_dark = (159, 82, 42, 255)
    fur_light = (255, 190, 95, 255)
    outline = (52, 34, 36, 255)
    eye = (25, 31, 32, 255)

    draw.ellipse((28, 34, 88, 70), fill=fur, outline=outline, width=3)
    draw.ellipse((76, 24, 112, 58), fill=fur, outline=outline, width=3)
    draw.polygon([(82, 30), (88, 8), (97, 29)], fill=fur, outline=outline)
    draw.polygon([(100, 30), (113, 10), (111, 38)], fill=fur, outline=outline)
    draw.polygon([(86, 28), (89, 16), (94, 29)], fill=(250, 164, 150, 255))
    draw.polygon([(103, 30), (110, 18), (109, 35)], fill=(250, 164, 150, 255))

    draw.ellipse((90, 38, 96, 44), fill=eye)
    draw.ellipse((105, 38, 111, 44), fill=eye)
    draw.polygon([(99, 46), (103, 46), (101, 50)], fill=(90, 47, 55, 255))
    draw.arc((94, 48, 102, 57), 15, 150, fill=outline, width=2)
    draw.arc((101, 48, 110, 57), 30, 165, fill=outline, width=2)

    for y in (42, 49, 56):
        draw.line((77, y, 55, y - 5), fill=outline, width=1)
        draw.line((113, y, 127, y - 5), fill=outline, width=1)

    draw.arc((12, 20, 42, 58), 105, 350, fill=outline, width=8)
    draw.arc((14, 21, 40, 56), 105, 350, fill=fur, width=5)

    for x in (36, 54, 72):
        draw.line((x, 37, x + 12, 69), fill=fur_dark, width=4)
    draw.ellipse((32, 64, 50, 76), fill=fur_dark, outline=outline, width=2)
    draw.ellipse((66, 64, 84, 76), fill=fur_dark, outline=outline, width=2)
    draw.ellipse((48, 30, 62, 38), fill=fur_light)
    draw.ellipse((62, 31, 76, 39), fill=fur_light)
    image.save(path)


def create_tiled_image(source_path: Path, target_path: Path, width: int, height: int) -> None:
    source = Image.open(source_path).convert("RGBA")
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    for y in range(0, height, source.height):
        for x in range(0, width, source.width):
            image.paste(source, (x, y))
    image.save(target_path)


def ensure_assets() -> dict[str, Path]:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    wall_tiled = ASSETS_DIR / "wall_tiled.png"
    ground_tiled = ASSETS_DIR / "ground_tiled.png"
    player = ASSETS_DIR / "sprite_player.png"

    if not WALL_SOURCE.exists():
        raise FileNotFoundError(f"Coloque o arquivo wall.png em {WALL_SOURCE}")
    if not GROUND_SOURCE.exists():
        raise FileNotFoundError(f"Coloque o arquivo ground.png em {GROUND_SOURCE}")

    ground_height = Image.open(GROUND_SOURCE).height
    create_tiled_image(WALL_SOURCE, wall_tiled, WORLD_WIDTH, SCREEN_HEIGHT)
    create_tiled_image(GROUND_SOURCE, ground_tiled, WORLD_WIDTH, ground_height)
    create_player(player)

    return {
        "wall": wall_tiled,
        "ground": ground_tiled,
        "player": player,
    }


def compile_shader(source: str, shader_type: int) -> int:
    shader = glCreateShader(shader_type)
    glShaderSource(shader, source)
    glCompileShader(shader)
    if not glGetShaderiv(shader, GL_COMPILE_STATUS):
        log = glGetShaderInfoLog(shader).decode("utf-8", errors="replace")
        raise RuntimeError(f"Falha ao compilar shader:\n{log}")
    return shader


def create_program() -> int:
    vertex = compile_shader(VERTEX_SHADER, GL_VERTEX_SHADER)
    fragment = compile_shader(FRAGMENT_SHADER, GL_FRAGMENT_SHADER)
    program = glCreateProgram()
    glAttachShader(program, vertex)
    glAttachShader(program, fragment)
    glLinkProgram(program)
    if not glGetProgramiv(program, GL_LINK_STATUS):
        log = glGetProgramInfoLog(program).decode("utf-8", errors="replace")
        raise RuntimeError(f"Falha ao linkar programa:\n{log}")
    glDeleteShader(vertex)
    glDeleteShader(fragment)
    return program


def ortho(left: float, right: float, bottom: float, top: float) -> np.ndarray:
    return np.array(
        [
            [2.0 / (right - left), 0.0, 0.0, -((right + left) / (right - left))],
            [0.0, 2.0 / (top - bottom), 0.0, -((top + bottom) / (top - bottom))],
            [0.0, 0.0, -1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=np.float32,
    )


def model_matrix(x: float, y: float, width: float, height: float, flip_x: bool = False, flip_y: bool = False) -> np.ndarray:
    sx = -width if flip_x else width
    sy = -height if flip_y else height
    cx = x + width * 0.5
    cy = y + height * 0.5
    return np.array(
        [
            [sx, 0.0, 0.0, cx],
            [0.0, sy, 0.0, cy],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=np.float32,
    )


def create_quad() -> tuple[int, int]:
    vertices = np.array(
        [
            -0.5, -0.5, 0.0, 0.0,
            0.5, -0.5, 1.0, 0.0,
            0.5, 0.5, 1.0, 1.0,
            -0.5, -0.5, 0.0, 0.0,
            0.5, 0.5, 1.0, 1.0,
            -0.5, 0.5, 0.0, 1.0,
        ],
        dtype=np.float32,
    )
    vao = glGenVertexArrays(1)
    vbo = glGenBuffers(1)
    glBindVertexArray(vao)
    glBindBuffer(GL_ARRAY_BUFFER, vbo)
    glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)
    stride = 4 * ctypes.sizeof(ctypes.c_float)
    glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(0))
    glEnableVertexAttribArray(0)
    glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(2 * ctypes.sizeof(ctypes.c_float)))
    glEnableVertexAttribArray(1)
    glBindBuffer(GL_ARRAY_BUFFER, 0)
    glBindVertexArray(0)
    return vao, vbo


def load_texture(path: Path) -> Texture:
    image = Image.open(path).convert("RGBA")
    data = np.asarray(image, dtype=np.uint8)
    height, width = data.shape[:2]

    tex_id = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tex_id)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, width, height, 0, GL_RGBA, GL_UNSIGNED_BYTE, np.flipud(data))
    glBindTexture(GL_TEXTURE_2D, 0)
    return Texture(tex_id=tex_id, width=width, height=height)


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(value, high))


def main() -> None:
    paths = ensure_assets()

    if not glfw.init():
        raise RuntimeError("Nao foi possivel iniciar GLFW")

    glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
    glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
    glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
    glfw.window_hint(glfw.RESIZABLE, glfw.FALSE)

    window = glfw.create_window(SCREEN_WIDTH, SCREEN_HEIGHT, WINDOW_TITLE, None, None)
    if window is None:
        glfw.terminate()
        raise RuntimeError("Nao foi possivel criar a janela")

    glfw.make_context_current(window)
    glViewport(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    program = create_program()
    vao, vbo = create_quad()
    u_projection = glGetUniformLocation(program, "uProjection")
    u_model = glGetUniformLocation(program, "uModel")
    u_texture = glGetUniformLocation(program, "uTexture")

    layers = [
        SceneLayer(load_texture(paths["wall"]), y=0.0, parallax=0.18),
        SceneLayer(load_texture(paths["ground"]), y=430.0, parallax=1.00),
    ]
    player_tex = load_texture(paths["player"])
    player = Player(player_tex, x=180.0, y=342.0, width=128.0, height=96.0)

    projection = ortho(0.0, float(SCREEN_WIDTH), float(SCREEN_HEIGHT), 0.0)
    glfw.set_time(0.0)

    print("Controles: setas movem o personagem | ESC sai")
    print("Camadas: fundo, chao e personagem")

    try:
        while not glfw.window_should_close(window):
            dt = min(float(glfw.get_time()), 0.05)
            glfw.set_time(0.0)
            glfw.poll_events()
            if glfw.get_key(window, glfw.KEY_ESCAPE) == glfw.PRESS:
                break

            dx = 0.0
            dy = 0.0
            if glfw.get_key(window, glfw.KEY_LEFT) == glfw.PRESS:
                dx -= 1.0
            if glfw.get_key(window, glfw.KEY_RIGHT) == glfw.PRESS:
                dx += 1.0
            if glfw.get_key(window, glfw.KEY_UP) == glfw.PRESS:
                dy -= 1.0
            if glfw.get_key(window, glfw.KEY_DOWN) == glfw.PRESS:
                dy += 1.0

            length = float(np.hypot(dx, dy))
            if length > 0.0:
                dx /= length
                dy /= length
                player.x = clamp(player.x + dx * PLAYER_SPEED * dt, 30.0, WORLD_WIDTH - player.width - 30.0)
                player.y = clamp(player.y + dy * PLAYER_SPEED * dt, 310.0, 365.0)
                if dx < 0.0:
                    player.facing_left = True
                elif dx > 0.0:
                    player.facing_left = False

            camera_x = clamp(player.x - 260.0, 0.0, WORLD_WIDTH - SCREEN_WIDTH)
            glClearColor(0.40, 0.75, 0.92, 1.0)
            glClear(GL_COLOR_BUFFER_BIT)

            glUseProgram(program)
            glUniformMatrix4fv(u_projection, 1, GL_TRUE, projection)
            glUniform1i(u_texture, 0)
            glBindVertexArray(vao)

            for layer in layers:
                draw_x = -camera_x * layer.parallax
                glUniformMatrix4fv(
                    u_model,
                    1,
                    GL_TRUE,
                    model_matrix(
                        draw_x,
                        layer.y,
                        float(layer.texture.width),
                        float(layer.texture.height),
                    ),
                )
                glBindTexture(GL_TEXTURE_2D, layer.texture.tex_id)
                glDrawArrays(GL_TRIANGLES, 0, 6)

            player_screen_x = player.x - camera_x
            glUniformMatrix4fv(
                u_model,
                1,
                GL_TRUE,
                model_matrix(player_screen_x, player.y, player.width, player.height, player.facing_left, flip_y=True),
            )
            glBindTexture(GL_TEXTURE_2D, player.texture.tex_id)
            glDrawArrays(GL_TRIANGLES, 0, 6)

            glBindTexture(GL_TEXTURE_2D, 0)
            glBindVertexArray(0)
            glfw.swap_buffers(window)
    finally:
        for layer in layers:
            glDeleteTextures(1, [layer.texture.tex_id])
        glDeleteTextures(1, [player.texture.tex_id])
        glDeleteBuffers(1, [vbo])
        glDeleteVertexArrays(1, [vao])
        glDeleteProgram(program)
        glfw.destroy_window(window)
        glfw.terminate()


if __name__ == "__main__":
    main()
