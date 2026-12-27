# captions and cards as raw RGBA: 4 bytes w, 4 bytes h, pixels
import struct,sys,os
from PIL import Image,ImageDraw,ImageFont,ImageFilter
V='D:/gw_scratch/video/'; os.makedirs(V+'cap',exist_ok=True)
Y=(236,190,62,255); W=(240,243,240,255); G=(176,186,182,255); BG=(12,17,17,215)
def F(n,b='Bold Condensed'):
    f=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',n); f.set_variation_by_name(b); return f
def save(im,n):
    im.save(V+'cap/'+n+'.png'); open(V+'cap/'+n+'.rgba','wb').write(struct.pack('<ii',*im.size)+im.convert('RGBA').tobytes())
def lower(n,cat,title,sub=''):
    a,b,c=F(24,'SemiBold SemiCondensed'),F(74),F(30,'SemiLight SemiCondensed'); d=ImageDraw.Draw(Image.new('RGBA',(1,1)))
    w=int(max(d.textlength(cat,a)+len(cat)*2,d.textlength(title,b),d.textlength(sub,c)))+74; h=176 if sub else 136
    im=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(im); d.rectangle((0,0,w,h),fill=BG); d.rectangle((0,0,8,h),fill=Y)
    x=34
    for ch in cat: d.text((x,14),ch,Y,a); x+=d.textlength(ch,a)+2
    d.text((32,40),title,W,b)
    if sub: d.text((34,124),sub,G,c)
    save(im,n)
def tag(n,t,on=False):
    f=F(38); d=ImageDraw.Draw(Image.new('RGBA',(1,1))); w=int(d.textlength(t,f))+44; im=Image.new('RGBA',(w,60),Y if on else BG); ImageDraw.Draw(im).text((22,8),t,(14,17,17,255) if on else W,f); save(im,n)
def center(n,lines,shade=120):
    im=Image.new('RGBA',(1920,1080),(5,8,8,shade)); d=ImageDraw.Draw(im); y=(1080-sum(s*1.18 for _,s,_,_ in lines))/2
    for t,s,c,st in lines:
        f=F(s,st); w=d.textlength(t,f); d.text(((1920-w)/2+3,y+4),t,(0,0,0,160),f); d.text(((1920-w)/2,y),t,c,f); y+=s*1.18
    save(im,n)
def rule(n,w): save(Image.new('RGBA',(w,6),Y),n)
if __name__=='__main__':
    SB='SemiBold SemiCondensed'
    center('title',[('S.T.A.L.K.E.R.',44,Y,SB),('GLOBAL WAR',190,W,'Bold Condensed'),('на движке IX-Ray',56,G,SB)],110)
    center('title2',[('ЧТО ИЗМЕНИЛОСЬ',150,W,'Bold Condensed'),('по сравнению с оригиналом',56,Y,SB)],110)
    center('end',[('GLOBAL WAR IX',180,W,'Bold Condensed'),('Та же война. Новый движок.',56,Y,SB)],150)
    tag('was','БЫЛО: оригинал'); tag('now','СТАЛО: IX-Ray',True)
    lower('ak','ГАНПЛЕЙ','ЖИВАЯ ОТДАЧА','АК и советское оружие: жёсткая, с подбросом ствола')
    lower('scar','ГАНПЛЕЙ','МЯГКАЯ ОТДАЧА НАТО','У каждого ствола свой характер')
    lower('fast','ГАНПЛЕЙ','БЫСТРОЕ ПРИЦЕЛИВАНИЕ','Без инерции и задержки')
    lower('fire','ГАНПЛЕЙ','РЕЖИМЫ ОГНЯ НА HUD','Одиночный, отсечка, очередь')
    lower('neon','ПРИЦЕЛЫ','НЕОНОВЫЕ СЕТКИ','Форма и цвет меняются на лету')
    lower('scope','ПРИЦЕЛЫ','ПРОЗРАЧНАЯ ОПТИКА','3x, 4x и зум: видно всё вокруг')
    lower('mods','ОРУЖИЕ','МОДУЛИ НА СТВОЛЕ','Дуло, рукоять, магазин, приклад. Рука держит рукоять')
    lower('inv','ИНТЕРФЕЙС','НОВЫЙ ИНВЕНТАРЬ','Ячейки модулей прямо под оружием')
    lower('prone','ДВИЖЕНИЕ','ПОЛОЖЕНИЕ ЛЁЖА','Отдельная клавиша в настройках')
    lower('lean','ДВИЖЕНИЕ','ПЛАВНЫЕ НАКЛОНЫ','Сильнее угол, мягче ход')
    lower('park','ДВИЖЕНИЕ','ПАРКУР','Заборы, плиты, камни: одна клавиша')
    lower('hud','ИНТЕРФЕЙС','НОВЫЙ HUD','Компактный, с полосой захвата точки')
    lower('menu','ИНТЕРФЕЙС','ГЛАВНОЕ МЕНЮ','Всё в одном стиле')
    lower('pda','ИНТЕРФЕЙС','НОВЫЙ КПК','Карта, группировки, статистика')
    lower('ng','ИНТЕРФЕЙС','СОЗДАНИЕ ПЕРСОНАЖА','Портреты, снаряжение, сложность')
    lower('modes','ВОЙНА','НОВЫЕ РЕЖИМЫ','«Последний рубеж» и «Гегемония»')
    lower('diff','ВОЙНА','УРОВНИ СЛОЖНОСТИ','От новичка до мастера, меняются в игре')
    lower('editor','ВОЙНА','СВОЯ ГРУППИРОВКА','Имя, нашивка, лидер, снаряжение')
    lower('repair','ВОЙНА','МЕНЮ РЕМОНТА','Видно, что чинить и на сколько')
    lower('war','ВОЙНА','БОИ ЗА ТОЧКИ','Живучие бойцы, скрипты войны переписаны')
    lower('gfx','ДВИЖОК','НОВАЯ ГРАФИКА','Рендер IX-Ray вместо OpenXRay')
    im=Image.new('RGBA',(1000,560),(0,0,0,0)); d=ImageDraw.Draw(im); d.rectangle((0,0,1000,560),fill=(12,17,17,225)); d.rectangle((0,0,8,560),fill=Y)
    d.text((44,24),'ПЕРФОРМАНС',W,F(74)); d.text((46,112),'IX-Ray, 1080p, RTX 3060 Ti',G,F(30,'SemiLight SemiCondensed'))
    for i,(a,b,c) in enumerate([('148','FPS в среднем','Армейские склады'),('667 → 110','мс, фриз при появлении отрядов','замер до и после оптимизации'),('130 → 23','мс, самый долгий кадр войны','старые и новые скрипты')]):
        y=176+i*124; d.text((44,y),a,Y,F(92)); x=44+430; d.text((x,y+18),b,W,F(38,'SemiBold SemiCondensed')); d.text((x,y+62),c,G,F(28,'SemiLight SemiCondensed'))
    save(im,'perf')
