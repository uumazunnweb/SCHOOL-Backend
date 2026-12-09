# DARUSSAHABA — Backend (Hausa)

Makaranta ɗaya. Django + DRF + PostgreSQL, Render.

## Matakai 5 na deploy
1. Saka wannan folder a GitHub repo naka.
2. A Render: New → Blueprint (`render.yaml`) ko Web Service + PostgreSQL. Build: `./build.sh`.
3. A Environment ka cike: `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `FRONTEND_URL` (adireshin frontend ɗinka), `SCHOOL_NAME=DARUSSAHABA`, da `OWNER_EMAIL`, `OWNER_PHONE`, `OWNER_INITIAL_PASSWORD` (ka zaɓi na ka; kar ka rubuta a code ko chat).
4. Deploy. Build zai yi migrate, ya ƙirƙiri GM (Owner) da makarantar. Buɗe `/healthz`.
5. GM ya shiga da asusun da ka saka; za a tilasta masa canza password.

## Yadda ake ba mutum matsayi
Mutum yana rajista (suna, waya, adireshi) → yana ganin shafin jira → GM ya shiga **Mutane** → **Ba da matsayi** → Malami → icons na malami suna fitowa da kansu.

## GM kaɗai
Icon ɗin **Tsaro**: canza password ɗinsa da sake saita password na kowane mutum (`POST /api/v1/owner/members/<id>/reset-password`, ana rubuta a audit).

## Gargaɗi
- Disk ɗin Render kyauta na ɗan lokaci ne: uploads suna ɓacewa; yi amfani da persistent disk ko S3.
- Canza/rotate duk wani sirri da aka taɓa liƙawa a chat.
- `seed_demo` yana ƙirƙirar bayanan karya ne kawai idan ka gudanar da shi da kanka.

## Zato
- Babu Dockerfile a asali; Render yana amfani da Python runtime (`render.yaml`).
- Shafi na 3 da 17 ba su da zane (Teachers/Staff suna da jerin masu sauƙi).
