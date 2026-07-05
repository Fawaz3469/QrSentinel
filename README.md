# QR Sentinel

Scan the QR before the QR scams you.

QR codes are everywhere now — menus, parking meters, posters, payment stickers — and that's exactly why scammers love them. Slap a fake QR sticker over a real one, and people cheerfully walk straight into a phishing page. QR Sentinel is a Flask web app that opens the QR safely first: upload a QR image, it decodes the URL inside, runs it through a threat engine, and tells you straight — Safe, Suspicious, or Malicious — on a live dashboard with a redirect chain visualizer, a scan history ledger, a threat gauge, and even its own QR generator. Dark mode included, obviously.

## How it works, in simple words

A QR code is like a folded note someone hands you — you can't see what's written until you open it, and by then it's too late. QR Sentinel is the friend who opens the note first. It unfolds the QR, reads the address inside, and checks it the way you'd check a stranger: does it pretend to be something it's not (fake "https." at the start)? Does it hide behind raw numbers instead of a proper name? Is it stuffed with too many layers, like a scammer burying the truth? Does it whisper urgent words like "login", "verify", "pay"? Every bad sign adds points, and points make the verdict: enough points and it's Malicious, a few and it's Suspicious, clean and it's Safe. Then it shows you the whole journey that link would've taken you on, hop by hop, so nothing sneaks around a corner.

## The scoring, plainly

Protocol obfuscation like "https." tricks adds 60 points. IP-based URLs instead of domain names add 60. Five or more stacked subdomains or path segments add 45. Bait keywords like pay, login and verify add 40. A score of 60 or more is Malicious, 25 or more is Suspicious, anything below is Safe.

## Run it

```bash
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000, upload a QR image (try the ones in `sample qrs/`), get your verdict.

On macOS, pyzbar needs zbar first: `brew install zbar`.

Tech: Python 3, Flask, pyzbar + OpenCV for decoding, python-whois for domain checks, vanilla JS with Chart.js on the front. The whole app lives in one file, `app.py`, frontend included.

---

enjoy guyzz - a fawaz code
