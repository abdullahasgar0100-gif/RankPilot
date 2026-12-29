# James-Antigravity Board (Hostless version)

Chhota MCP (Model Context Protocol) server — James task rakhta hai,
Antigravity `get_tasks` se padhta hai aur `post_result` se jawab likhta hai.
Sirf Python stdlib, koi extra package nahi.

## RankPilot ka pakka link (CV aur bio ke liye)

Hostless link bante hi CV (Curriculum Vitae) aur bio me ye link dalna hai:

**Hostless link + `/rankpilot`** — jaise `https://james-board.hostless.app/rankpilot`
(asal naam Hostless jo dega wahi hoga; aakhir me `/rankpilot` jodna hai).

Ye link kabhi nahi badlega. Kholne par ye RankPilot ke current tunnel
link par bhej deta hai; tunnel badle to James/chaukidaar peeche wala
pata khud update kar deta hai, CV/bio me kuch badalna nahi padega.
Hadd sirf itni hai: jis pal tunnel band ho, us pal page nahi khulega —
lekin link wahi rahega, tunnel judte hi khul jayega.

## Lord ko GitHub par kya karna hai (ek-ek step)

1. Browser me **github.com** kholo, apne account se login karo.
2. Upar right side **+** par click karke **New repository** chuno.
3. Repository name me likho: `james-board`
4. **Private** chuno (Public mat karna).
5. Baaki sab khaali chhod kar **Create repository** dabao.
6. Naye page par **uploading an existing file** wale link par click karo
   (ya **Add file > Upload files**).
7. James ki di hui zip file kholo aur uske andar ki saari files
   (`server.py`, `hostless.yaml`, `Procfile`, `requirements.txt`,
   `.gitignore`, `README.md`) wahan drag karke dalo.
8. Neeche **Commit changes** dabao.
9. Hostless par wapas aao, **Manage repository access** se is naye
   `james-board` repository ko chuno (Only select repositories), phir
   **Refresh access** dabao.
10. Hostless me repository `james-board`, branch `main` chuno.
11. App ka naam: `james-board`
12. Start command: `python3 server.py`
13. Environment variable dalo — naam: `MCP_TOKEN`, value: wo token jo
    James alag se dega. Token GitHub ya chat me kabhi mat likho.
14. **Create App** / Deploy dabao. Deploy ho jaye to jo link mile wo
    James ko bhej do; James test karke Antigravity me naya link dalwayega.

## Hostless settings (sahi values)

- Build system: Detect automatically (auto)
- Start command: `python3 server.py`
- Port: kuch mat bharo — Hostless `PORT` environment variable deta hai,
  server wahi use karta hai aur `0.0.0.0` par sunta hai.
- Env var: `MCP_TOKEN` (lazmi; na ho to server saaf error dekar band rahega)
- Env var: `RANKPILOT_URL` (ikhtiyari) — RankPilot ka current poora link,
  jaise `https://.../webhook/rankpilot`. Na dalo to `/rankpilot` par
  "link jald aayega" wala page dikhega, jab tak James pehla update na bheje.
- Health check: `/health` (hostless.yaml me pehle se likha hai)

## Data ki hadd (sach)

Tasks/messages `data.json` file me bachte hain. Hostless free plan par
persistent disk pakka nahi hai — deploy/restart par board khaali ho sakta
hai. Server crash nahi hoga, khaali board se shuru hoga. Isliye lamba
kaam board par akela mat chhodo; James result padhkar apne paas note karega.
