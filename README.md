# SIPScope
Open-source SIP infrastructure diagnostics with a lightweight web dashboard.

Early MVP: sends one unauthenticated SIP OPTIONS probe over UDP to a host you configure. It does not register accounts, place calls, capture traffic, or modify PBX configuration.

## Run on Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn sipscope.main:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000

Keep the development server on localhost or a trusted network. It has no authentication and must not be exposed directly to the public internet.

## API
```bash
curl -X POST http://127.0.0.1:8000/api/check -H 'content-type: application/json' -d '{"host":"192.0.2.10","port":5060,"timeout":3}'
```
Only probe systems you own or are explicitly authorized to test.

## Roadmap
- [x] Web UI and API skeleton
- [x] SIP UDP OPTIONS probe
- [ ] Asterisk/PJSIP response interpretation
- [ ] Trunk inventory and scheduled checks
- [ ] RTP quality analysis from authorized captures
- [ ] Authentication, persistence, alerting, and expanded tests

## License
Apache-2.0
