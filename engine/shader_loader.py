from OpenGL.GL import *
from OpenGL.GL.shaders import compileProgram, compileShader

def load_shaders(vertex_filepath, fragment_filepath):
    with open(vertex_filepath, 'r') as f:
        vertex_src = f.read()
    with open(fragment_filepath, 'r') as f:
        fragment_src = f.read()
        
    shader = compileProgram(
        compileShader(vertex_src, GL_VERTEX_SHADER),
        compileShader(fragment_src, GL_FRAGMENT_SHADER)
    )
    return shader