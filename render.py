
from pathlib import Path
import math
import argparse
import json
import subprocess
import tempfile
import wave
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
W, H, FPS, RATE = 1280, 720, 24, 24000
BG, INK, SOFT, MINT, PURPLE, ORANGE = '#12243C', '#12243C', '#EAF0F5', '#B8F4D6', '#DFD8FF', '#FFD6A0'
WHITE, SKY, MUTED = '#FFFDF7', '#CBEAFF', '#AFC4D8'
DATA = json.loads((ROOT/'scenes.json').read_text(encoding='utf-8-sig'))

@lru_cache(maxsize=None)
def font(size, bold=False):
    for directory, name in [
        (Path('C:/Windows/Fonts'), 'arialbd.ttf' if bold else 'arial.ttf'),
        (Path('/usr/share/fonts/truetype/dejavu'), 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'),
    ]:
        path = directory/name
        if path.exists():
            return ImageFont.truetype(str(path), size)
    raise RuntimeError('No font with Cyrillic support')

def wrap(text, maximum, face):
    lines, line = [], ''
    for word in text.split():
        trial = f'{line} {word}'.strip()
        if line and face.getlength(trial) > maximum:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]

def lines(draw, x, y, items, face, color, leading, anchor='lt'):
    for idx, item in enumerate(items):
        draw.text((x, y+idx*leading), item, font=face, fill=color, anchor=anchor)

def rounded(draw, rect, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(rect, radius, fill=fill, outline=outline, width=width)

def icon(draw, kind, x, y):
    if kind == 'client':
        rounded(draw,(x-27,y-20,x+27,y+13),6,INK)
        rounded(draw,(x-22,y-15,x+22,y+7),3,'#EAF6FF')
        draw.line((x-17,y+21,x+17,y+21),fill=INK,width=4)
        draw.line((x,y+11,x,y+21),fill=INK,width=4)
    elif kind == 'db':
        draw.rectangle((x-23,y-13,x+23,y+16),fill=INK)
        draw.ellipse((x-23,y+5,x+23,y+23),fill=INK)
        draw.ellipse((x-23,y-22,x+23,y-4),fill='#F7FDFF',outline=INK,width=4)
        draw.arc((x-23,y-2,x+23,y+12),0,180,fill='#F7FDFF',width=2)
    elif kind == 'files':
        rounded(draw,(x-25,y-17,x+5,y+18),5,INK)
        rounded(draw,(x-15,y-11,x+28,y+19),5,INK)
        draw.line((x-13,y+1,x+20,y+1),fill=WHITE,width=3)
    elif kind == 'event':
        draw.polygon([(x-26,y+3),(x+1,y-22),(x+1,y-5),(x+27,y-5),(x,y+22),(x,y+3)],fill=INK)
    else:
        for dy in (-12,10):
            rounded(draw,(x-27,y+dy-8,x+27,y+dy+8),5,INK)
            draw.ellipse((x-17,y+dy-3,x-11,y+dy+3),fill=MINT)
            draw.line((x+1,y+dy,x+17,y+dy),fill=WHITE,width=2)

def person(draw,x,y,t):
    up=round(math.sin(t*2.2)*4)
    y+=up
    draw.ellipse((x-97,y+196,x+91,y+224),fill='#DCE7EA')
    draw.polygon([(x-40,y+110),(x+39,y+110),(x+55,y+183),(x+21,y+213),(x-2,y+165),(x-21,y+213),(x-57,y+194)],fill=INK)
    rounded(draw,(x-60,y+22,x+60,y+145),42,'#5160BD')
    draw.line((x+40,y+46,x+88,y+67,x+116,y+27+round(math.sin(t*3)*8)),fill='#5160BD',width=25,joint='curve')
    draw.ellipse((x+104,y+15,x+128,y+39),fill='#F9C39D')
    draw.ellipse((x-53,y-65,x+53,y+39),fill='#F9C39D')
    draw.pieslice((x-55,y-68,x+55,y+22),180,352,fill=INK)
    draw.ellipse((x-22,y-9,x-14,y+1),fill=INK)
    draw.ellipse((x+15,y-9,x+23,y+1),fill=INK)
    draw.arc((x-12,y+4,x+13,y+17),0,180,fill='#8C4740',width=3)
    draw.line((x-44,y+94,x-16,y+113),fill='#8190E3',width=5)

def node(draw, x,y,label,kind,fill, phase=0):
    y+=round(2.5*math.sin(phase))
    box=(x-68,y-63,x+68,y+63)
    rounded(draw,(box[0]+4,box[1]+6,box[2]+4,box[3]+6),18,'#D6E3E9')
    rounded(draw,box,18,fill,outline='#B4C9D7',width=1)
    icon(draw,kind,x,y-14)
    label_lines=wrap(label,119,font(17,True))
    lines(draw,x,y+20,label_lines,font(17,True),INK,19,'mt')

def flow(draw,x1,y1,x2,y2,phase,color='#526AA1',reverse=False):
    vx,vy=x2-x1,y2-y1
    d=math.hypot(vx,vy)
    ux,uy=vx/d,vy/d
    trim=min(d*.39,72 if abs(vx)>abs(vy) else 68)
    ax,ay=x1+ux*trim,y1+uy*trim
    bx,by=x2-ux*trim,y2-uy*trim
    draw.line((ax,ay,bx,by),fill=color,width=3)
    draw.polygon([(bx,by),(bx-11*ux-5*uy,by-11*uy+5*ux),(bx-11*ux+5*uy,by-11*uy-5*ux)],fill=color)
    q=1-phase if reverse else phase
    px,py=ax+(bx-ax)*q,ay+(by-ay)*q
    draw.ellipse((px-8,py-8,px+8,py+8),fill='#0F9B6F',outline='#EDF9F3',width=2)

CHAIN = {
    'basis': [('Клиент','client',SKY),('Сервер','server',PURPLE)],
    'fs': [('Программа','client',SKY),('Общие файлы','files',ORANGE)],
    'rda': [('Клиент','client',SKY),('СУБД','db',MINT)],
    'dbs': [('Клиент','client',SKY),('СУБД и правила','db',MINT)],
    'as': [('Браузер','client',SKY),('Сервер приложений','server',PURPLE),('СУБД','db',MINT)],
    'services': [('Склад','server',PURPLE),('Брокер','event',ORANGE),('Уведомления','server',MINT)],
}
PAYLOAD = {'basis':'Запрос и ответ','fs':'Чтение файла','rda':'SQL-запрос','dbs':'Вызов процедуры','as':'Создать резерв','services':'Событие «Резерв создан»'}

def animation(draw,key,t,part):
    f=(t*.78)%1
    if key in CHAIN:
        specs=CHAIN[key]
        xs=[782,1104] if len(specs)==2 else [741,935,1129]
        y=310
        for i in range(len(xs)-1):
            flow(draw,xs[i],y,xs[i+1],y,(f+i*.21)%1,reverse=key not in ('services','fs') and int(t*.78)%2==1)
        for i,(label,kind,col) in enumerate(specs):
            node(draw,xs[i],y,label,kind,col,t*2+i)
        s=PAYLOAD[key]
        sw=font(23,True).getlength(s)
        rounded(draw,(936-sw/2-16,425,936+sw/2+16,465),14,'#DBEBE9')
        draw.text((936,445),s,font=font(23,True),fill=INK,anchor='mm')
    elif key == 'p2p':
        coords=[(790,370),(1086,370),(938,218)]
        for i in range(3):
            a,b=coords[i],coords[(i+1)%3]
            flow(draw,*a,*b,(f+i*.23)%1,color='#198866')
        for i,(x,y) in enumerate(coords):
            node(draw,x,y,['Узел A','Узел B','Узел C'][i],'client',[SKY,MINT,PURPLE][i],t+i)
        if part==1:
            rounded(draw,(771,459,1105,504),15,ORANGE)
            draw.text((938,482),'Служба поиска участников',font=font(22,True),fill=INK,anchor='mm')
    else:
        person(draw,787,318,t)
        if key=='intro':
            node(draw,1071,225,'Интерфейс','client',SKY,t)
            node(draw,1071,377,'Данные','db',MINT,t+1)
            flow(draw,1071,225,1071,377,f)
        else:
            for i,(tag,col) in enumerate([('Нагрузка',SKY),('Целостность',MINT),('Сопровождение',PURPLE)]):
                x=977+round(7*math.sin(t*2+i))
                y=210+i*89
                rounded(draw,(x,y,x+205,y+57),15,col)
                draw.text((x+103,y+29),tag,font=font(21,True),fill=INK,anchor='mm')

def background(index):
    image=Image.new('RGB',(W,H),BG)
    draw=ImageDraw.Draw(image)
    key,title,subtitle,notes,_=DATA[index]
    for x in range(27,1280,36):
        for y in range(29,560,36):
            draw.ellipse((x,y,x+2,y+2),fill='#29415A')
    rounded(draw,(632,92,1221,553),35,WHITE)
    for x in range(656,1214,28):
        for y in range(114,551,28):
            draw.ellipse((x,y,x+2,y+2),fill='#D5E4E9')
    draw.text((62,54),'АРХИТЕКТУРА РИС',font=font(21,True),fill=MINT,anchor='lt')
    title_size=44 if key=='intro' else 54
    title_lines=wrap(title,540,font(title_size,True))
    lines(draw,62,121,title_lines,font(title_size,True),WHITE,title_size+7)
    sub_y=125+len(title_lines)*(title_size+7)
    sublines=wrap(subtitle,512,font(26))
    lines(draw,63,sub_y,sublines,font(26),SKY,32)
    return image, max(sub_y+len(sublines)*32+28,322 if key=='intro' else 293), notes

def frame(index,elapsed,part,caption,progress,base,notes_y,notes):
    image=base.copy()
    draw=ImageDraw.Draw(image)
    key=DATA[index][0]
    for i,note in enumerate(notes):
        note_lines=wrap(note,480,font(23))
        fill=MINT if min(i,1)==part else '#DCEAFE'
        y=notes_y+i*65
        draw.ellipse((65,y+7,77,y+19),fill=fill)
        lines(draw,89,y,note_lines,font(23),fill,27)
    animation(draw,key,elapsed,part)
    rounded(draw,(52,574,1228,676),22,'#1C3654')
    subtitle_lines=wrap(caption,1090,font(26))
    top=626-((len(subtitle_lines)*31)//2)
    lines(draw,640,top,subtitle_lines,font(26),WHITE,31,'mt')
    draw.rounded_rectangle((53,690,1227,695),2,fill='#345472')
    if progress>.004:
        draw.rounded_rectangle((53,690,53+1174*progress,695),2,fill='#80E0BB')
    return image

def audio_timeline(work):
    cues=[]
    silence=b'\0\0'
    with wave.open(str(work/'full.wav'),'wb') as sound:
        sound.setparams((1,2,RATE,0,'NONE','not compressed'))
        for key,*_,speech in DATA:
            for i,text in enumerate(speech):
                src=ROOT/'voice-dmitri'/f'{key}-{i}.mp3'
                if not src.is_file(): raise FileNotFoundError(src)
                raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(src),'-f','s16le','-ac','1','-ar',str(RATE),'-'])
                lead,tail=(RATE//5,RATE*2//5) if i==0 else (RATE//12,RATE//2)
                samples=len(raw)//2+lead+tail
                count=math.ceil(samples*FPS/RATE)
                pad=count*RATE//FPS-samples
                sound.writeframesraw(silence*lead+raw+silence*(tail+pad))
                cues.append((count,text))
    return cues

def timestamp(frames):
    ms=round(frames/FPS*1000)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02}.{ms%1000:03}'

def make_movie(output,preview):
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as working:
        work=Path(working)
        if preview:
            for i in range(len(DATA)):
                base,y,notes=background(i)
                im=frame(i,3.8,0,DATA[i][4][0],i/len(DATA),base,y,notes)
                im.resize((768,432)).save(output/f'scene-{i+1:02}.png')
            return
        cues=audio_timeline(work)
        total=sum(c[0] for c in cues)
        proc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',str(work/'full.wav'),'-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-b:a','112k','-af','rubberband=tempo=1:pitch=0.74:formant=preserved:pitchq=quality,highpass=f=58,equalizer=f=145:t=q:w=0.9:g=2.2,equalizer=f=355:t=q:w=1.15:g=-1.7,equalizer=f=2480:t=q:w=1.1:g=1.2,acompressor=threshold=0.14:ratio=2.2:attack=18:release=145,loudnorm=I=-17:TP=-1.5:LRA=9,apad','-ar','48000','-shortest','-movflags','+faststart',str(output/'ris.mp4')],stdin=subprocess.PIPE)
        seen=0
        vtt=['WEBVTT','']
        try:
            for i in range(len(DATA)):
                base,notes_y,notes=background(i)
                elapsed=0
                for part in range(2):
                    count,caption=cues[2*i+part]
                    vtt += [f'{timestamp(seen)} --> {timestamp(seen+count)}',caption,'']
                    for _ in range(count):
                        image=frame(i,elapsed/FPS,part,caption,seen/total,base,notes_y,notes)
                        proc.stdin.write(image.tobytes())
                        seen+=1
                        elapsed+=1
                if i==0:
                    frame(i,3.8,0,cues[0][1],0,base,notes_y,notes).save(output/'poster.png')
                print(f'Scene {i+1}/{len(DATA)}',flush=True)
        finally:
            proc.stdin.close()
            result=proc.wait()
        if result:
            raise RuntimeError(f'ffmpeg exited with {result}')
        (output/'ru.vtt').write_text('\n'.join(vtt),encoding='utf-8')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--preview',action='store_true')
    args=parser.parse_args()
    make_movie(args.out,args.preview)
