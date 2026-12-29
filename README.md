# RankPilot

RankPilot ka chhota background service — MCP (Model Context Protocol)
server, sirf Python stdlib, koi extra package nahi. Board par task rakhe
jate hain, worker `get_tasks` se padhta hai aur `post_result` se jawab
likhta hai.

## Pakka link

**https://rankpilot.hostless.app/rankpilot**

Ye link kabhi nahi badlega. Kholne par ye RankPilot ke current address
par bhej deta hai; peeche wala pata badle to background system khud
update kar deta hai, link me kuch badalna nahi padega.

## Deploy (Hostless)

1. GitHub repository `rankpilot`, branch `main`.
2. App ka naam: `rankpilot`
3. Build system: Detect automatically
4. Start command: `python3 server.py`
5. Environment variable: naam `MCP_TOKEN`, value surakshit token.
   Token code, repository ya chat me kabhi mat likho.
6. Port khaali chhodo — Hostless `PORT` environment variable deta hai,
   server wahi use karta hai aur `0.0.0.0` par sunta hai.
7. Health check: `/health`

Ikhtiyari env var: `RANKPILOT_URL` — RankPilot ka current poora link,
jaise `https://.../webhook/rankpilot`. Na dalo to `/rankpilot` par
"link jald aayega" wala page dikhega, jab tak pehla update na aaye.

## Data ki hadd

Tasks/messages memory me rehte hain aur `data.json` me save hone ki
koshish hoti hai. Hostless free plan par persistent disk pakka nahi hai —
deploy/restart par board khaali ho sakta hai. Server crash nahi hoga,
khaali board se shuru hoga, aur background system zaroori pata dobara
bhej dega.
