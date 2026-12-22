"""Actualiza los numeros de assets/stats.svg con datos publicos de GitHub."""
import datetime, json, os, re, urllib.request

def stats(D):
    R,V,G='#e4002b','#046a38','#ffd100'
    C={'TypeScript':'#4a90e2','JavaScript':'#f7df1e','CSS':'#a57bff','HTML':'#ff6a3d','PHP':'#9aa5e0','Python':'#ffd43b'}
    o=''
    for i,(v,l) in enumerate([(D['commits'],'commits al año'),(D['prs'],'pull requests'),(D['contribs'],'contribuciones'),(D['repos'],'repositorios'),(D['racha'],'días, mejor racha')]):
        x=64+i*216
        o+=f'<rect x="{x}" y="24" width="204" height="190" rx="14" fill="#07140d" opacity=".78"/><rect x="{x}" y="24" width="204" height="10" rx="5" fill="{[R,G,V,G,R][i]}"/><text class="a" x="{x+102}" y="134" font-size="78" fill="#fff" text-anchor="middle">{v}</text><text class="b" x="{x+102}" y="186" font-size="31" fill="{G}" text-anchor="middle">{l}</text>'
    o+=f'<rect x="64" y="236" width="1072" height="336" rx="14" fill="#07140d" opacity=".78"/><text class="a" x="100" y="290" font-size="38" fill="{G}" letter-spacing="1">LENGUAJES MÁS USADOS</text>'
    m=max(p for _,p in D['langs'])
    for i,(n,p) in enumerate(D['langs'][:6]):
        y=334+i*41;w=max(8,620*p/m);c=C.get(n,'#cfd8d3')
        o+=f'<text class="b" x="100" y="{y}" font-size="34" fill="#fff">{n}</text><rect x="300" y="{y-22}" width="620" height="22" rx="11" fill="#fff" opacity=".12"/><rect class="br" style="transform-origin:300px 0" x="300" y="{y-22}" width="{w:.0f}" height="22" rx="11" fill="{c}"/><text class="b" x="1100" y="{y}" font-size="34" fill="#fff" text-anchor="end">{p:.1f}%</text>'
    return o


def gql(query, variables):
    req = urllib.request.Request(
        'https://api.github.com/graphql',
        data=json.dumps({'query': query, 'variables': variables}).encode(),
        headers={'Authorization': 'bearer ' + os.environ['GITHUB_TOKEN'], 'Content-Type': 'application/json'})
    res = json.load(urllib.request.urlopen(req, timeout=30))
    if res.get('errors'):
        raise SystemExit(res['errors'])
    return res['data']['user']


BASE = '''query($u:String!){user(login:$u){createdAt pullRequests{totalCount}
publicos:repositories(ownerAffiliations:OWNER,privacy:PUBLIC){totalCount}
contributionsCollection{totalCommitContributions}
repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}'''
ANIO = '''query($u:String!,$a:DateTime!,$b:DateTime!){user(login:$u){contributionsCollection(from:$a,to:$b){
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}'''


def datos(user):
    u = gql(BASE, {'u': user})
    dias, total = {}, 0
    for y in range(int(u['createdAt'][:4]), datetime.date.today().year + 1):
        c = gql(ANIO, {'u': user, 'a': f'{y}-01-01T00:00:00Z', 'b': f'{y}-12-31T23:59:59Z'})
        c = c['contributionsCollection']['contributionCalendar']
        total += c['totalContributions']
        for w in c['weeks']:
            for d in w['contributionDays']:
                dias[d['date']] = d['contributionCount']
    mejor = actual = 0
    for f in sorted(dias):
        actual = actual + 1 if dias[f] else 0
        mejor = max(mejor, actual)
    tam = {}
    for r in u['repositories']['nodes']:
        for e in r['languages']['edges']:
            tam[e['node']['name']] = tam.get(e['node']['name'], 0) + e['size']
    s = sum(tam.values()) or 1
    langs = [[n, 100 * v / s] for n, v in sorted(tam.items(), key=lambda x: -x[1])[:6]] or [['Sin datos', 0.1]]
    return dict(commits=u['contributionsCollection']['totalCommitContributions'], prs=u['pullRequests']['totalCount'],
                contribs=total, repos=u['publicos']['totalCount'], racha=mejor, langs=langs)


if __name__ == '__main__':
    ruta = 'assets/stats.svg'
    svg = open(ruta, encoding='utf-8').read()
    nuevo = '<!--INI-->' + stats(datos(os.environ['USUARIO'])) + '<!--FIN-->'
    svg, n = re.subn(r'<!--INI-->.*?<!--FIN-->', lambda m: nuevo, svg, flags=re.S)
    assert n == 1, 'No encontre las marcas en stats.svg'
    open(ruta, 'w', encoding='utf-8').write(svg)
