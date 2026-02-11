const scanBtn = document.getElementById("scanBtn");
const scanStatus = document.getElementById("scan-status");
const matchBox = document.getElementById("match-name");
const personText = document.getElementById("personText");
const scanBar = document.getElementById("scanBar");

/* SOUND FX */
const scanSfx = new Audio("https://assets.mixkit.co/sfx/preview/mixkit-scanning-sci-fi-alarm-905.mp3");
const okSfx = new Audio("https://assets.mixkit.co/sfx/preview/mixkit-achievement-bell-600.mp3");
const failSfx = new Audio("https://assets.mixkit.co/sfx/preview/mixkit-system-beep-buzzer-fail-2964.mp3");

/* AI VOICE */
function speak(text) {
    const msg = new SpeechSynthesisUtterance(text);
    msg.rate = 0.9;
    msg.pitch = 0.9;
    speechSynthesis.speak(msg);
}

/* TYPE EFFECT */
function typeText(text) {
    personText.innerText = "";
    matchBox.classList.remove("hidden");

    let i = 0;
    const intv = setInterval(() => {
        if (i < text.length) {
            personText.innerText += text[i++];
        } else clearInterval(intv);
    }, 120);
}

/* SCAN BAR */
function runBar() {
    scanBar.style.width = "0%";
    let p = 0;
    const intv = setInterval(() => {
        p += 5;
        scanBar.style.width = p + "%";
        if (p >= 100) clearInterval(intv);
    }, 100);
}

/* MAIN */
scanBtn.addEventListener("click", async () => {
    scanBtn.disabled = true;
    scanStatus.innerText = "SCANNING...";
    matchBox.classList.add("hidden");
    document.body.classList.remove("success", "failed");

    scanSfx.play();
    runBar();

    setTimeout(async () => {
        const res = await fetch("/match_status");
        const data = await res.json();

        if (data.name !== "NOT MATCHED") {
            document.body.classList.add("success");
            scanStatus.innerText = "ACCESS GRANTED";
            okSfx.play();
            speak("Access Granted");
            typeText(data.name);
        } else {
            document.body.classList.add("failed");
            scanStatus.innerText = "ACCESS DENIED";
            failSfx.play();
            speak("Access Denied");
            typeText("NOT MATCHED");
        }

        scanBtn.disabled = false;
    }, 2000);
});
