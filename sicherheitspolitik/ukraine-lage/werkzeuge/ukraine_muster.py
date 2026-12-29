# Erzeugt ukraine-muster.svg: Kreuzstich-Raute in Blau/Gelb auf Leinen (eigene Zeichnung)
N=20; C=5  # Zellen je Kachel, Pixel je Zelle
B,G='#0057B7','#E8B400'
cells={}
m=N//2
for y in range(N):
  for x in range(N):
    d=abs(x-m)+abs(y-m)
    if d==8: cells[(x,y)]=B          # äußere Raute
    elif d==5: cells[(x,y)]=G        # innere Raute
    elif d<=2 and (x==m or y==m): cells[(x,y)]=B   # Kreuz in der Mitte
    elif d==10 and (x in (0,) or y in (0,)): cells[(x,y)]=G  # Ecken-Rauten (Kachelrand)
# kleine gelbe Ecksterne zwischen den Rauten
for (x,y) in [(0,0),(1,0),(0,1),(N-1,0),(0,N-1)]:
  cells[(x%N,y%N)]=G
out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{N*C}" height="{N*C}"><!-- Ukraine-Muster: eigene Zeichnung, angelehnt an geometrische Kreuzstich-Ornamente; Blau/Gelb der Landesflagge; Grundfarbe kommt aus dem CSS -->']
for col in (B,G):
  op='.55' if col==B else '.7'
  d=''.join(f'M{x*C+.5} {y*C+.5}l{C-1} {C-1}m0 -{C-1}l-{C-1} {C-1}' for (x,y),c in sorted(cells.items()) if c==col)
  out.append(f'<path d="{d}" stroke="{col}" stroke-opacity="{op}" stroke-width="1.3" stroke-linecap="round" fill="none"/>')
out.append('</svg>')
open(__import__('pathlib').Path(__file__).resolve().parent.parent/'ukraine-muster.svg','w').write(''.join(out))
