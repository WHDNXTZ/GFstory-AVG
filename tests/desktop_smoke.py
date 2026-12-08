"""Drive the actual desktop renderer with the network disabled and an isolated save directory."""

import argparse
import base64
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

import requests
import websocket

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".build"
SHOTS = CACHE / "screens"


class Desktop:
    def __init__(self, exe, profile, dev):
        args = [str(exe)]
        if dev:
            args.append(str(ROOT))
        args += [
            "--headless",
            "--disable-gpu",
            "--remote-debugging-port=0",
            "--remote-debugging-address=127.0.0.1",
            "--user-data-dir=" + str(profile),
        ]
        self.log = (profile / "smoke-runtime.log").open("ab")
        env = os.environ.copy()
        env.pop("ELECTRON_RUN_AS_NODE", None)
        self.process = subprocess.Popen(
            args,
            cwd=ROOT,
            stdout=self.log,
            stderr=self.log,
            env=env,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        self.errors, self.external = [], set()
        portfile = profile / "DevToolsActivePort"
        end = time.time() + 35
        while time.time() < end:
            if self.process.poll() is not None:
                raise RuntimeError("Desktop exited; see " + str(self.log.name))
            try:
                port = portfile.read_text().splitlines()[0]
                targets = requests.get(
                    f"http://127.0.0.1:{port}/json/list", timeout=1
                ).json()
                target = next(
                    t
                    for t in targets
                    if t["type"] == "page" and t["url"].startswith("archive://game")
                )
                self.ws = websocket.create_connection(
                    target["webSocketDebuggerUrl"], timeout=15, suppress_origin=True
                )
                break
            except (
                OSError,
                ValueError,
                StopIteration,
                IndexError,
                requests.RequestException,
            ):
                time.sleep(0.15)
        else:
            self.process.terminate()
            raise TimeoutError("No desktop renderer; see " + str(self.log.name))
        self.sequence = 0
        self.cdp("Runtime.enable")
        self.cdp("Page.enable")
        self.cdp("Network.enable")
        self.cdp(
            "Network.emulateNetworkConditions",
            offline=True,
            latency=0,
            downloadThroughput=0,
            uploadThroughput=0,
        )
        self.cdp(
            "Emulation.setDeviceMetricsOverride",
            width=1440,
            height=900,
            deviceScaleFactor=1,
            mobile=False,
        )
        self.cdp("Page.reload", ignoreCache=True)
        self.wait(
            "document.body?.dataset.view === 'splash' && document.querySelector('#splash img')?.naturalWidth > 0"
        )
        self.wait(
            "document.body?.dataset.view === 'home' && !document.querySelector('#splash')"
        )

    def cdp(self, method, **params):
        self.sequence += 1
        self.ws.send(
            json.dumps({"id": self.sequence, "method": method, "params": params})
        )
        while True:
            data = json.loads(self.ws.recv())
            if data.get("method") == "Runtime.exceptionThrown":
                self.errors.append(str(data["params"]["exceptionDetails"]))
            if data.get("method") == "Network.requestWillBeSent":
                url = data["params"]["request"]["url"]
                if url.startswith(("http:", "https:", "ws:", "wss:")):
                    self.external.add(url)
            if data.get("id") == self.sequence:
                if "error" in data:
                    raise RuntimeError(data["error"])
                return data.get("result", {})

    def js(self, expression):
        result = self.cdp(
            "Runtime.evaluate",
            expression=expression,
            awaitPromise=True,
            returnByValue=True,
            userGesture=True,
        )
        if "exceptionDetails" in result:
            raise RuntimeError(
                result["exceptionDetails"]
                .get("exception", {})
                .get("description", str(result))
            )
        return result["result"].get("value")

    def wait(self, expr, timeout=12):
        end = time.time() + timeout
        while time.time() < end:
            try:
                if self.js(expr):
                    return
            except RuntimeError as exc:
                if "context" not in str(exc).lower():
                    raise
            time.sleep(0.08)
        raise AssertionError(
            f"Timeout: {expr}\n{self.js('document.body?.innerText')[:600]}"
        )

    def click(self, selector):
        selector = json.dumps(selector)
        self.wait(f"!!document.querySelector({selector})")
        self.js(f"document.querySelector({selector}).click()")

    def action(self, action, value=None, parent=""):
        self.click(
            parent
            + '[data-act="'
            + action
            + '"]'
            + (f'[data-value="{value}"]' if value is not None else "")
        )

    def field(self, selector, value, event="input"):
        self.js(f"""(() => {{ const el=document.querySelector({json.dumps(selector)});el.value={json.dumps(value)};
            el.dispatchEvent(new Event('{event}',{{bubbles:true}})); }})()""")

    def shot(self, name):
        time.sleep(0.35)
        dest = SHOTS / (name + ".jpg")
        dest.write_bytes(
            base64.b64decode(
                self.cdp("Page.captureScreenshot", format="jpeg", quality=90)["data"]
            )
        )

    def close(self):
        try:
            self.js("window.archiveDesktop.windowAction('close')")
            self.process.wait(timeout=12)
        except (
            OSError,
            RuntimeError,
            websocket.WebSocketException,
            subprocess.TimeoutExpired,
        ):
            if self.process.poll() is None:
                self.process.terminate()
        finally:
            self.ws.close()
            self.log.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path)
    args = parser.parse_args()
    installed = args.exe is not None
    exe = args.exe or CACHE / "tools/electron/electron.exe"
    SHOTS.mkdir(parents=True, exist_ok=True)
    profile = Path(tempfile.mkdtemp(prefix="desktop-qa-", dir=CACHE))
    game = exe.parent / "resources/app/game" if installed else ROOT / "game"
    catalog = json.loads((game / "data/catalog.json").read_bytes())
    people = json.loads((game / "data/dolls.json").read_bytes())
    chapter = catalog["chapters"][0]
    first, second = chapter["scenes"][:2]
    owner = next(d for d in people if d["id"] == 55)
    skin = next(k for k in owner["skins"] if k["kind"] == "装扮寄语")

    def state():
        return app.js("window.archiveDesktop.read().then(r=>r.data)")

    def menu():
        app.js(
            "document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))"
        )
        app.wait(
            "document.querySelector('dialog').classList.contains('modal-reader-menu')"
        )

    app = Desktop(exe, profile, not installed)
    try:
        app.shot("title-fresh")
        assert not app.js(
            "document.querySelector('.title-screen').classList.contains('has-cg')"
        )
        app.action("nav", "gallery")
        assert not app.js("!!document.querySelector('.cg-card')")
        app.action("nav", "dolls")
        assert not app.js("!!document.querySelector('.doll-card')")
        app.action("nav", "chapters")
        assert (
            app.js("document.querySelectorAll('.scene-row:not(:disabled)').length") == 1
        )
        app.action("home")
        app.action("settings")
        app.action("about")
        credits = app.js("document.querySelector('.about-copy').textContent")
        assert all(s in credits for s in ("MIT", "散爆网络", "gfUnpack", "CC BY-NC-SA 4.0", "CC BY-SA 3.0"))
        assert app.js("!!document.querySelector('dialog [data-act=notices]')")
        app.action("dialog-close", parent="dialog ")
        app.field("[data-pref=speed]", 0, "input")
        app.field("[data-pref=speed]", 0, "change")
        app.action("dialog-close", parent="dialog ")
        app.action("continue")
        app.wait("document.body.dataset.view === 'reader'")
        assert not app.js("document.querySelector('#mast nav') !== null")
        # Twenty steps reach a real M4 sprite in the opening scene.
        app.js("for(let i=0;i<20;i++) document.querySelector('.stage-hit').click()")
        app.wait("document.querySelector('.cast-member img')?.naturalHeight > 100")
        original = app.js(
            "document.querySelector('.cast-member img').getAttribute('src')"
        )
        line = app.js("document.querySelector('#line').textContent")
        menu()
        assert app.js(
            "[...document.querySelectorAll('.pause-options button')].map(b=>b.textContent.trim())"
        ) == ["存档", "读档", "档案", "历史log", "继续", "返回主界面"]
        app.action("history", parent="dialog ")
        assert line in app.js("document.querySelector('.log-scroll').textContent")
        app.action("dialog-close", parent="dialog ")
        menu()
        app.action("save-menu", parent="dialog ")
        app.action("write-slot", 0, parent="dialog ")
        app.wait("!document.querySelector('dialog').open")
        menu()
        app.action("nav", "dolls", parent="dialog ")
        app.action("doll", 55)
        app.wait("document.querySelector('.person-bio')?.textContent.length>10")
        app.shot("dossier")
        app.action("dossier-tab", "装扮")
        app.action("preview-skin", skin["id"])
        assert not app.js("!!document.querySelector('[data-act=equip-skin]')")
        app.action("dossier-story", skin["scene"])
        app.wait("document.body.dataset.view === 'reader'")
        app.wait(
            "window.archiveDesktop.read().then(r=>r.data?.auto?.trail?.length===1)"
        )
        app.close()
        app = Desktop(exe, profile, not installed)
        app.action("continue")
        app.wait("document.body.dataset.view === 'reader'")
        assert state()["auto"]["scene"] == skin["scene"]
        app.js(
            "for(let i=0;i<10 && !document.querySelector('dialog').open;i++) document.querySelector('.stage-hit').click()"
        )
        app.wait("document.querySelector('dialog').classList.contains('modal-end')")
        app.action("finish-side")
        app.wait("document.querySelector('dialog').classList.contains('modal-dossier')")
        app.action("equip-skin", skin["id"])
        app.wait("document.querySelector('.dossier-visual img')?.naturalHeight > 100")
        app.shot("wardrobe")
        app.action("dialog-close", parent="dialog ")
        app.action("back-reader")
        app.wait("document.querySelector('#line')?.textContent === " + json.dumps(line))
        assert (
            app.js("document.querySelector('.cast-member img').getAttribute('src')")
            == "media/" + skin["image"]
        )
        app.shot("reader")
        menu()
        app.action("nav", "dolls", parent="dialog ")
        app.action("doll", 55)
        app.action("dossier-tab", "装扮")
        app.action("skin-mode", "original")
        app.action("dialog-close", parent="dialog ")
        app.action("back-reader")
        assert (
            app.js("document.querySelector('.cast-member img').getAttribute('src')")
            == original
        )
        app.action("advance")
        m16_default = "a9eeac9ffd8c6a445783.webp"
        app.wait(
            f"!!document.querySelector('.cast-member img[src=\"media/{m16_default}\"]')"
        )
        m16_line = app.js("document.querySelector('#line').textContent")
        menu()
        app.action("nav", "dolls", parent="dialog ")
        assert app.js(
            f'!!document.querySelector(\'[data-act=doll][data-value="54"] img[src="thumbs/{m16_default}"]\')'
        )
        app.action("doll", 54)
        app.wait(
            f"document.querySelector('.dossier-visual img[src=\"media/{m16_default}\"]')?.naturalWidth > 100"
        )
        app.shot("m16-default")
        app.action("dossier-tab", "装扮")
        app.action("preview-skin", 4506)
        assert (
            app.js("document.querySelector('.skin-detail h3').textContent")
            == "道路的指引者"
        )
        assert not app.js("!!document.querySelector('[data-act=equip-skin]')")
        app.action("dialog-close", parent="dialog ")
        app.action("back-reader")
        app.wait(
            "document.querySelector('#line')?.textContent === " + json.dumps(m16_line)
        )
        menu()
        app.action("nav", "saves", parent="dialog ")
        app.action("load-slot", 0)
        app.wait("document.querySelector('#line')?.textContent === " + json.dumps(line))
        app.js(
            "for(let i=0;i<16 && !document.querySelector('dialog').open;i++) document.querySelector('.stage-hit').click()"
        )
        app.wait("document.querySelector('dialog').classList.contains('modal-end')")
        app.action("play", second["id"], parent="dialog ")
        app.wait("!document.querySelector('dialog').open")
        menu()
        app.action("home", parent="dialog ")
        app.wait(
            "document.querySelector('.title-screen')?.classList.contains('has-cg')"
        )
        app.shot("title")
        p = state()
        assert first["id"] in p["finished"] and skin["scene"] in p["finished"]
        assert p["wardrobe"]["55"] == {"skin": skin["id"], "custom": False} and len(
            p["met"]
        ) < len(people)
        owned = [
            g for g in catalog["gallery"] if g["image"] in p["seen"] and g["featured"]
        ]
        assert any(
            g["image"]
            in app.js("document.querySelector('.title-backdrop').getAttribute('style')")
            for g in owned
        )
        app.action("nav", "gallery")
        app.action("cg", 0)
        app.wait("document.querySelector('.lightbox-image img')?.naturalWidth > 100")
        app.action("dialog-close", parent="dialog ")
        app.shot("gallery")
        app.action("nav", "chapters")
        assert (
            app.js("document.querySelectorAll('.scene-row:not(:disabled)').length") == 2
        )
        assert not app.external and not app.errors, (app.external, app.errors)
        assert app.js("new Audio().canPlayType('audio/mp4')") != ""
    finally:
        app.close()
    app = Desktop(exe, profile, not installed)
    try:
        app.action("continue")
        app.wait(
            "document.querySelector('.scene-crumb')?.textContent.includes("
            + json.dumps(second["title"])
            + ")"
        )
        assert state()["wardrobe"]["55"]["skin"] == skin["id"]
        menu()
        app.action("home", parent="dialog ")
        app.cdp(
            "Emulation.setDeviceMetricsOverride",
            width=820,
            height=550,
            deviceScaleFactor=1,
            mobile=False,
        )
        assert app.js(
            "[...document.querySelectorAll('.title-menu button')].every(b=>{let r=b.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight&&r.right<=innerWidth})"
        )
        assert not app.external and not app.errors, (app.external, app.errors)
    finally:
        app.close()
    # 1.0 allowed free jumps. Import a real saved branch, preserve its answers and
    # ensure its unrelated future chapter does not open the rest of the campaign.
    alternate = next(c for c in catalog["chapters"] if c["name"].endswith("有序紊流"))
    bundle = json.loads(
        (game / "data/stories" / (alternate["id"] + ".json")).read_bytes()
    )
    scene = next(
        s for s in alternate["scenes"] if any("choices" in e for e in bundle[s["id"]])
    )
    program = bundle[scene["id"]]
    step = next(i for i, e in enumerate(program) if "choices" in e)
    choices = program[step]["choices"]
    snap = {"scene": scene["id"], "at": step, "answers": {}, "end": False, "time": 1}
    coverage = json.loads((game / "data/coverage.json").read_bytes())
    farewell = coverage["sources"]["-18-5-2first.txt"]
    farewell_program = json.loads(
        (game / "data/stories" / (farewell["chapter"] + ".json")).read_bytes()
    )[farewell["scene"]]
    fade = farewell_program[-1]
    assert fade["bg"] and "blank" in fade["flags"]
    before_fade = {**snap, "scene": farewell["scene"], "at": len(farewell_program) - 2}
    legacy_profile = Path(tempfile.mkdtemp(prefix="legacy-qa-", dir=CACHE))
    (legacy_profile / "profile.json").write_text(
        json.dumps(
            {
                "version": 1,
                "slots": [snap, None, None, None, before_fade, None],
                "auto": snap,
                "finished": [],
                "seen": [],
                "settings": {"speed": 0},
            }
        ),
        "utf8",
    )
    app = Desktop(exe, legacy_profile, not installed)
    try:
        app.action("continue")
        app.wait("!!document.querySelector('.choices button')")
        app.action("choice", choices[0][0])
        menu()
        app.action("save-menu", parent="dialog ")
        app.action("write-slot", 1)
        app.wait("!document.querySelector('dialog').open")
        menu()
        app.action("nav", "saves", parent="dialog ")
        app.action("load-slot", 0)
        app.wait("!!document.querySelector('.choices button')")
        app.action("choice", choices[-1][0])
        save = state()
        assert save["slots"][1]["answers"][str(step)] == choices[0][0]
        assert save["auto"]["answers"][str(step)] == choices[-1][0]
        assert (
            set(save["legacy"]) == {scene["id"], farewell["scene"]}
            and len(save["finished"]) <= 1
        )
        assert fade["bg"] not in save["seen"]
        menu()
        app.action("nav", "saves", parent="dialog ")
        app.action("load-slot", 4)
        app.wait(
            "document.querySelector('#line')?.textContent === "
            + json.dumps(farewell_program[-2]["text"])
        )
        app.action("advance")
        app.wait(
            "document.querySelector('.player')?.classList.contains('fade-to-black')"
        )
        assert (
            app.js("getComputedStyle(document.querySelector('.stage-bg')).visibility")
            == "visible"
        )
        assert (
            app.js("getComputedStyle(document.querySelector('.stage-bg')).opacity")
            != "0"
        )
        app.wait(
            "Number(getComputedStyle(document.querySelector('.stage-bg')).opacity) < 0.01"
        )
        assert fade["bg"] in state()["seen"]
        assert not app.external and not app.errors, (app.external, app.errors)
    finally:
        app.close()
    print(
        "PASS: offline intro, chapter locks, CG, six menu actions, exact return, independent costumes, saves, restart and legacy branch migration.",
        flush=True,
    )


if __name__ == "__main__":
    main()
