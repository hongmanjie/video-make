"""Rebuild the procedural teaching prop. Optional: pip install --target .cache/mgl moderngl glcontext"""
from pathlib import Path
import argparse,sys
from PIL import Image
base=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(base/'.cache/mgl'))
import moderngl
def render(res,frames,steps):
    gl=moderngl.create_standalone_context(require=330)
    prog=gl.program(vertex_shader="""#version 330
    out vec2 uv;
    void main(){vec2 p=vec2(gl_VertexID==1?3:-1,gl_VertexID==2?3:-1);gl_Position=vec4(p,0,1);uv=p;}""",
        fragment_shader=Path(__file__).with_suffix('.glsl').read_text('utf8'))
    screen=gl.simple_framebuffer((res*8,res*5),components=3)
    screen.use()
    vao=gl.vertex_array(prog,[])
    target=base/'public'/'models'/('tabletop' if steps==18 else f'tabletop-{steps}')
    target.mkdir(parents=True,exist_ok=True)
    for i in frames:
        prog['phase'].value=i/steps
        vao.render(vertices=3)
        image=Image.frombytes('RGB',screen.size,screen.read(alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        image.resize((res*4,res*5//2),Image.Resampling.LANCZOS).save(target/f'{i:02}.webp',quality=94,method=5)
        print(i,flush=True)
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--size',type=int,default=320)
    cli.add_argument('--steps',type=int,default=180)
    cli.add_argument('--frames',nargs='+',type=int)
    args=cli.parse_args()
    render(args.size,args.frames or range(args.steps+1),args.steps)

