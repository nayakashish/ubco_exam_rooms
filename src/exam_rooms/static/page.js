let data = DATA;

const BUILDINGS = {
  ART: "Arts", ASC: "Arts and Sciences Centre", COM: "Commons", EME: "Engineering, Management and Education",
  FIP: "Fipke Centre", LIB: "Library", SCI: "Science",
};
const STAYS = [["0", "Any length"], ["60", "1h"], ["120", "2h"], ["240", "4h"], ["visit", "Whole visit"]];
const STEP = 15;
const MATCHES_SHOWN = 15;

const $ = (id) => document.getElementById(id);

function h(tag, props = {}, ...children) {
  const element = document.createElement(tag);
  for (const [name, value] of Object.entries(props)) {
    if (name.startsWith("on")) element.addEventListener(name.slice(2), value);
    else if (name === "style") element.style.cssText = value;
    else if (value !== false && value != null) element.setAttribute(name, value === true ? "" : value);
  }
  element.append(...children.flat().filter((child) => child != null && child !== false));
  return element;
}

/* Saved in this browser */

function read(name, fallback) {
  try {
    return JSON.parse(localStorage.getItem(`exam-rooms:${name}`)) ?? fallback;
  } catch {
    return fallback;
  }
}

const saved = { starred: read("starred", []), hidden: read("hidden", []), courses: read("courses", []), pin: read("pin", null) };

function save(name, value) {
  saved[name] = value;
  try {
    localStorage.setItem(`exam-rooms:${name}`, JSON.stringify(value));
  } catch {
    toast("This browser is not saving your choices.");
  }
  render();
}

const toggled = (list, item) => (list.includes(item) ? list.filter((other) => other !== item) : [...list, item]);

/* Time and state */

const twoDigits = (number) => String(number).padStart(2, "0");
const dayList = () => Object.keys(data.days);

function now() {
  const date = new Date();
  return {
    day: `${date.getFullYear()}-${twoDigits(date.getMonth() + 1)}-${twoDigits(date.getDate())}`,
    time: date.getHours() * 60 + date.getMinutes(),
  };
}

const isOpenNow = ({ day, time }) => day in data.days && time >= data.dayStart && time < data.dayEnd;
const dayText = (day, options) => new Date(`${day}T12:00`).toLocaleDateString("en-CA", options);
const longDay = (day) => dayText(day, { weekday: "long", month: "long", day: "numeric" });
const shortDay = (day) => dayText(day, { weekday: "short", month: "short", day: "numeric" });

const state = { followNow: false, day: "", time: 0, stay: "0", leave: 17 * 60, building: "" };

const isPast = ({ day, time }, current) => day < current.day || (day === current.day && time < current.time - STEP);

function startState() {
  const current = now();
  const periodOver = current.day > dayList().at(-1);
  if (isOpenNow(current)) Object.assign(state, current, { followNow: true });
  else {
    const next = dayList().find((day) => day > current.day || (day === current.day && current.time < data.dayStart));
    Object.assign(state, { day: next ?? dayList()[0], time: 9 * 60 });
  }
  const url = new URLSearchParams(location.hash.slice(1));
  const asked = { day: url.get("day"), time: Number(url.get("time")) };
  if (isOpenNow(asked) && (periodOver || !isPast(asked, current))) Object.assign(state, asked, { followNow: false });
  if (STAYS.some(([value]) => value === url.get("stay"))) state.stay = url.get("stay");
  if (Number(url.get("leave"))) state.leave = Number(url.get("leave"));
  if (data.rooms.some((room) => building(room) === url.get("building"))) state.building = url.get("building");
}

function rememberInUrl() {
  const url = new URLSearchParams();
  if (!state.followNow) {
    url.set("day", state.day);
    url.set("time", state.time);
  }
  if (state.stay !== "0") url.set("stay", state.stay);
  if (state.stay === "visit") url.set("leave", state.leave);
  if (state.building) url.set("building", state.building);
  history.replaceState(null, "", `#${url}`);
}

function change(values) {
  Object.assign(state, values);
  render();
}

/** The chosen leaving time, or an hour from arrival if arrival has moved past it. */
const leaveTime = () => (state.leave > state.time ? state.leave : Math.min(data.dayEnd, Math.ceil(state.time / STEP) * STEP + 60));

function search() {
  const until = state.stay === "visit" ? leaveTime() : state.time + Number(state.stay);
  return findRooms(data, { day: state.day, time: state.time, until, skip: saved.hidden });
}

const inBuilding = (found) => (state.building ? found.filter((item) => building(item.room) === state.building) : found);

/* Controls */

function chip(label, pressed, onclick, props = {}) {
  return h("button", { type: "button", class: "chip", "aria-pressed": String(pressed), onclick, ...props }, label);
}

function renderControls(found) {
  const today = now().day;
  const myDays = new Set(examsFor(data, saved.courses).map((exam) => exam.day));
  $("days").replaceChildren(
    ...dayList().map((day) =>
      chip(
        [
          h("small", {}, day === today ? "Today" : dayText(day, { weekday: "short" })),
          h("b", {}, String(Number(day.slice(-2)))),
          myDays.has(day) && h("small", { class: "mine" }, "exam"),
        ],
        day === state.day,
        () => change({ day, followNow: false }),
        { "data-key": `day-${day}`, "aria-label": longDay(day) + (myDays.has(day) ? ", you have an exam" : "") },
      ),
    ),
  );
  const slider = $("time");
  slider.min = data.dayStart;
  slider.max = data.dayEnd - STEP;
  slider.value = state.time;
  slider.setAttribute("aria-valuetext", formatTime(state.time));
  $("time-text").textContent = formatTime(state.time);
  $("now").setAttribute("aria-pressed", String(state.followNow));
  $("now").disabled = !isOpenNow(now());

  $("stay").replaceChildren(
    ...STAYS.map(([value, label]) =>
      chip(label, value === state.stay, () => change({ stay: value }), { "data-key": `stay-${value}` }),
    ),
  );
  $("leave-field").hidden = state.stay !== "visit";
  const leaveTimes = [];
  for (let time = Math.ceil((state.time + 1) / STEP) * STEP; time <= data.dayEnd; time += STEP) leaveTimes.push(time);
  const leave = leaveTime();
  if (!leaveTimes.includes(leave)) leaveTimes.push(leave);
  $("leave").replaceChildren(
    ...leaveTimes.sort((a, b) => a - b).map((time) => h("option", { value: time, selected: time === leave }, formatTime(time))),
  );

  const codes = [...new Set(data.rooms.map(building))];
  const count = (code) => found.filter((item) => !code || building(item.room) === code).length;
  $("buildings").replaceChildren(
    ...["", ...codes].map((code) =>
      chip([code || "All", " ", h("small", {}, String(count(code)))], code === state.building, () => change({ building: code }), {
        "data-key": `building-${code}`,
        title: BUILDINGS[code],
        "aria-label": `${BUILDINGS[code] ?? (code || "All buildings")}, ${count(code)} rooms`,
      }),
    ),
  );
}

/* Results */

function strip(day, room, withLabels = false) {
  const span = data.dayEnd - data.dayStart;
  const place = (start, end) => `left:${((start - data.dayStart) / span) * 100}%;width:${((end - start) / span) * 100}%`;
  const { free, exams } = data.days[day][room];
  return h(
    "div",
    { class: "strip", "aria-hidden": "true" },
    free.map(([start, end]) =>
      h("i", { class: "free", style: place(start, end) }, withLabels && end - start >= 120 ? `${formatTime(start)} – ${formatTime(end)}` : ""),
    ),
    exams.flatMap((exam) => [
      h("i", { class: "clearing", style: place(exam.blocked, exam.start) }),
      h("i", { class: "exam", style: place(exam.start, exam.end), title: exam.courses.map(courseName).join(", ") }),
    ]),
    day === state.day && h("i", { class: "cursor", style: `left:${((state.time - data.dayStart) / span) * 100}%` }),
  );
}

function whenText(item) {
  if (item.nextExam) return `Leave by ${formatTime(item.end)}. Exam at ${formatTime(item.nextExam.start)}.`;
  return item.noExamsToday ? "No exams here all day." : "No more exams today.";
}

function starButton(room) {
  const on = saved.starred.includes(room);
  return h(
    "button",
    {
      type: "button", class: "star", "aria-pressed": String(on), "aria-label": `Star ${room}`, "data-key": `star-${room}`,
      title: on ? "Starred rooms come first" : "Star to keep this room first",
      onclick: () => save("starred", toggled(saved.starred, room)),
    },
    on ? "★" : "☆",
  );
}

function pinRoom(item) {
  save("pin", { room: item.room, day: state.day, start: state.time, until: state.stay === "visit" ? leaveTime() : null });
  scrollTo({ top: 0, behavior: "smooth" });
}

function card(item, found) {
  const backup = backupFor(item, found);
  return h(
    "article",
    { class: "card" },
    h(
      "div",
      { class: "card-top" },
      h("button", { type: "button", class: "room-name", "data-key": `room-${item.room}`, onclick: () => openRoom(item.room) }, item.room),
      h("span", { class: "left" }, item.nextExam ? formatLength(item.left) : "Rest of day"),
      starButton(item.room),
    ),
    h("p", { class: "when" }, whenText(item)),
    strip(state.day, item.room),
    item.stillClearing && h("p", { class: "warn" }, "An exam just ended here. People may still be leaving."),
    h(
      "div",
      { class: "card-bottom" },
      h("span", { class: "hint" }, backup && ["If it's locked, try ", h("button", { type: "button", class: "link", onclick: () => openRoom(backup.room) }, backup.room)]),
      h("button", { type: "button", "data-key": `use-${item.room}`, "aria-label": `Use ${item.room}`, onclick: () => pinRoom(item) }, "Use this room"),
    ),
  );
}

function cardGroup(title, note, items, found) {
  if (!items.length) return null;
  return h(
    "section",
    { class: "group" },
    h("h3", {}, title, note && h("small", {}, note)),
    h("div", { class: "cards" }, items.map((item) => card(item, found))),
  );
}

function renderResults(found) {
  const items = sortRooms(inBuilding(found), saved.starred);
  const need = { 0: "", visit: ` until ${formatTime(leaveTime())}` }[state.stay] ?? ` for ${formatLength(Number(state.stay))} or more`;
  $("count").textContent = `${items.length} ${items.length === 1 ? "room" : "rooms"} free${need}`;

  const mine = examsFor(data, saved.courses).filter((exam) => exam.day === state.day);
  const over = state.day < now().day;
  $("notice").replaceChildren(
    ...(over ? [h("p", { class: "notice" }, now().day > dayList().at(-1) ? "This exam period is over." : "This day is over.")] : []),
    ...mine.map((exam) => h("p", { class: "notice" }, `Your exam this day: ${courseName(exam.course)}, ${formatTime(exam.start)}, ${isOnline(exam) ? "online" : exam.rooms.join(" or ")}`)),
  );

  const lasts = (item) => !item.nextExam || item.left >= GOOD_STAY;
  const groups = items.length
    ? [
        cardGroup("Good for a while", "an hour or more", items.filter(lasts), found),
        cardGroup("Filling up soon", "less than an hour left", items.filter((item) => !lasts(item)), found),
      ]
    : [emptyMessage(found)];
  $("list").replaceChildren(...groups.filter(Boolean));

  $("hidden-rooms").replaceChildren(
    ...(saved.hidden.length
      ? [h("details", {}, h("summary", {}, `Hidden rooms (${saved.hidden.length})`), h("div", { class: "chips" }, saved.hidden.map((room) =>
          h("button", { type: "button", onclick: () => save("hidden", toggled(saved.hidden, room)) }, `Show ${room} again`))))]
      : []),
  );
}

function emptyMessage(found) {
  const elsewhere = state.building && found.length > 0;
  return h(
    "div",
    { class: "empty" },
    h("p", {}, elsewhere ? `Nothing in ${state.building} fits.` : "No room stays free that long."),
    elsewhere
      ? h("button", { type: "button", onclick: () => change({ building: "" }) }, `Show ${found.length} in other buildings`)
      : h("button", { type: "button", onclick: () => change({ stay: "0" }) }, "Show rooms free for any length"),
  );
}

/* The room in use */

function pinText(limit, here, left) {
  if (!limit) return "has an exam at that time now. Pick another room.";
  if (limit.end === null) return "No more exams here that day.";
  const reason = { room: "", plan: " as planned", mine: ` for ${courseName(limit.exam?.course ?? "")}` }[limit.why];
  if (here && left <= 0) return `Time to leave${reason}. It was ${formatTime(limit.end)}.`;
  return `Leave by ${formatTime(limit.end)}${reason}${here ? `, ${formatLength(left)} left` : ""}.`;
}

/** A room to swap to at `time`, close to the pinned one. */
function swapFor(pin, time) {
  const options = { day: pin.day, time, until: time + GOOD_STAY, skip: [...saved.hidden, pin.room] };
  return backupFor(pin, findRooms(data, options));
}

function swapPin(pin, room, start) {
  save("pin", { ...pin, room, start });
  toast(`Now using ${room}.`);
}

function pinLocked(pin, start) {
  const other = swapFor(pin, start);
  saved.pin = null;
  save("hidden", [...saved.hidden, pin.room]);
  if (other) swapPin(pin, other.room, start);
  else toast(`${pin.room} is hidden. Nothing else is free for an hour.`);
}

function renderPin() {
  const { pin } = saved;
  const current = now();
  const bar = $("pin");
  bar.hidden = !pin || pin.day < current.day;
  if (bar.hidden) return;

  const here = pin.day === current.day && current.time >= pin.start;
  const limit = leaveBy(data, pin, examsFor(data, saved.courses));
  const left = limit?.end == null ? Infinity : limit.end - current.time;
  const urgent = !limit || (here && left <= STEP);
  const start = here ? current.time : pin.start;
  const next = !limit || limit.why === "room" ? swapFor(pin, urgent ? start : limit.end) : null;

  bar.className = urgent ? "urgent" : "";
  bar.replaceChildren(
    h("div", {}, h("b", {}, pin.room), !here && `${shortDay(pin.day)}, from ${formatTime(pin.start)}. `, pinText(limit, here, left),
      next && !urgent && ` Then try ${next.room}.`),
    h(
      "div",
      { class: "actions" },
      next && urgent && h("button", { type: "button", onclick: () => swapPin(pin, next.room, start) }, `Move to ${next.room}`),
      limit && !urgent && h("button", { type: "button", onclick: () => pinLocked(pin, start) }, "It's locked"),
      limit?.end && left > 0 && h("button", { type: "button", onclick: () => download(`${pin.room}.ics`, calendarFile({ ...pin, end: limit.end }), "text/calendar") }, "Add to calendar"),
      h("button", { type: "button", onclick: () => save("pin", null) }, "Done"),
    ),
  );
}

function download(name, text, type) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  h("a", { href: url, download: name }).click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/* My exams */

function renderMyExams() {
  const current = now();
  $("my-exams").replaceChildren(
    ...examsFor(data, saved.courses).map((exam) => {
      const target = searchForExam(data, exam, current);
      const online = isOnline(exam);
      const label = online ? "Find a room to write it in" : "Find a room before it";
      return h(
        "div",
        { class: "my-exam" },
        h("div", {}, h("b", {}, courseName(exam.course)), h("span", {}, `${shortDay(exam.day)}, ${formatTime(exam.start)}`), h("span", {}, online ? "Online" : exam.rooms.join(" or "))),
        h(
          "div",
          { class: "actions" },
          target && h("button", { type: "button", "data-key": `find-${exam.course}`, onclick: () => showRoomsFor(target) }, label),
          h("button", { type: "button", class: "quiet", "aria-label": `Remove ${courseName(exam.course)}`, onclick: () => save("courses", toggled(saved.courses, exam.course)) }, "Remove"),
        ),
      );
    }),
  );
}

function showRoomsFor(target) {
  const current = now();
  change({ ...target, stay: "visit", followNow: target.day === current.day && target.time === current.time });
  $("count").scrollIntoView({ behavior: "smooth", block: "center" });
}

function renderMatches() {
  const text = $("course").value;
  const matches = matchCourses(data, text).filter((course) => !saved.courses.includes(course));
  $("matches").replaceChildren(
    ...matches.slice(0, MATCHES_SHOWN).map((course) =>
      h("button", { type: "button", onclick: () => addCourse(course) }, `Add ${courseName(course)}`),
    ),
    ...(matches.length > MATCHES_SHOWN ? [h("p", { class: "hint" }, `${matches.length - MATCHES_SHOWN} more. Keep typing.`)] : []),
    ...(text.trim().length >= 3 && !matches.length ? [h("p", { class: "hint" }, "No other exam matches. Try the code, such as COSC 111.")] : []),
  );
}

function addCourse(course) {
  $("course").value = "";
  save("courses", [...saved.courses, course]);
  renderMatches();
  $("course").focus();
}

/* Timeline and room details */

function renderTimeline() {
  const rooms = data.rooms.filter((room) => !saved.hidden.includes(room) && (!state.building || building(room) === state.building));
  const hours = [];
  for (let time = data.dayStart; time <= data.dayEnd; time += 120) hours.push(time);
  const span = data.dayEnd - data.dayStart;
  const axis = h("div", { class: "axis", "aria-hidden": "true" }, hours.map((time) =>
    h("span", { style: `left:${((time - data.dayStart) / span) * 100}%` }, formatTime(time).replace(":00", ""))));
  $("timeline").replaceChildren(
    h("div", { class: "row" }, h("span"), axis),
    ...rooms.map((room) =>
      h("div", { class: "row" }, h("button", { type: "button", class: "room-name", "data-key": `line-${room}`, onclick: () => openRoom(room) }, room), strip(state.day, room, true)),
    ),
  );
}

function pickTime(event) {
  const line = event.target.closest(".strip");
  if (!line) return;
  const box = line.getBoundingClientRect();
  const time = data.dayStart + ((event.clientX - box.left) / box.width) * (data.dayEnd - data.dayStart);
  const rounded = Math.floor(time / STEP) * STEP;
  change({ time: Math.min(data.dayEnd - STEP, Math.max(data.dayStart, rounded)), followNow: false });
}

function openRoom(room) {
  const dialog = $("room");
  const close = () => dialog.close();
  const found = freeAt(data, state.day, room, state.time);
  const hidden = saved.hidden.includes(room);
  dialog.replaceChildren(
    h("div", { class: "card-top" }, h("h2", { id: "room-title" }, room), h("button", { type: "button", onclick: close }, "Close")),
    h("p", {}, found ? whenText(found) : `In use at ${formatTime(state.time)}.`),
    h(
      "div",
      { class: "actions" },
      found && h("button", { type: "button", onclick: () => { close(); pinRoom(found); } }, "Use this room"),
      h("button", { type: "button", onclick: () => { close(); save("hidden", toggled(saved.hidden, room)); toast(hidden ? `${room} is back in the list.` : `${room} is hidden. Bring it back below the list.`); } },
        hidden ? "Show it again" : "Hide it, it's locked or no good"),
    ),
    h("h3", {}, "Every exam day"),
    ...dayList().map((day) => {
      const { free, exams } = data.days[day][room];
      const text = exams.length ? free.map(([start, end]) => `${formatTime(start)} – ${formatTime(end)}`).join(", ") : "No exams all day";
      return h("button", { type: "button", class: "room-day", "aria-current": day === state.day && "date", onclick: () => { close(); change({ day, followNow: false }); } },
        h("b", {}, shortDay(day)), h("span", {}, text), strip(day, room));
    }),
  );
  dialog.showModal();
  dialog.scrollTop = 0;
}

/* Schedule status, copying, messages */

function renderChecked(message = "") {
  const [day, clock] = data.fetchedAt.split("T");
  const [hour, minute] = clock.split(":").map(Number);
  $("checked").replaceChildren(
    `Exam times checked ${shortDay(day)}, ${formatTime(hour * 60 + minute)}. `,
    h("a", { href: data.source, target: "_blank", rel: "noreferrer" }, "Official schedule"),
    ...(data.live ? [" ", h("button", { type: "button", id: "refresh", onclick: refresh }, "Check again")] : []),
    message && h("span", { class: "warn" }, ` ${message}`),
  );
}

async function refresh() {
  $("refresh").disabled = true;
  $("refresh").textContent = "Checking…";
  try {
    const response = await fetch("/api/update", { method: "POST" });
    if (!response.ok) throw new Error(response.statusText);
    data = { ...(await response.json()), live: true };
    if (!(state.day in data.days)) state.day = dayList()[0];
    renderChecked();
    render();
    toast("Exam times are up to date.");
  } catch {
    renderChecked("Could not check. Showing the saved times.");
  }
}

let toastTimer;
function toast(message) {
  $("toast").textContent = message;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => ($("toast").textContent = ""), 4000);
}

/* Start */

function render() {
  const focused = document.activeElement?.dataset?.key;
  const found = search();
  renderControls(found);
  renderResults(found);
  renderPin();
  renderMyExams();
  renderTimeline();
  rememberInUrl();
  if (focused) document.querySelector(`[data-key="${CSS.escape(focused)}"]`)?.focus({ preventScroll: true });
}

function tick() {
  if (state.followNow) {
    if (isOpenNow(now())) return change(now());
    state.followNow = false;
  }
  renderPin();
}

$("time").addEventListener("input", (event) => change({ time: Number(event.target.value), followNow: false }));
$("now").addEventListener("click", () => change({ ...now(), followNow: true }));
$("leave").addEventListener("change", (event) => change({ leave: Number(event.target.value) }));
$("course").addEventListener("input", renderMatches);
$("course").addEventListener("keydown", (event) => event.key === "Enter" && $("matches").querySelector("button")?.click());
$("timeline").addEventListener("click", pickTime);
$("room").addEventListener("click", (event) => event.target === $("room") && $("room").close());
$("timeline-box").open = matchMedia("(min-width: 900px)").matches;
setInterval(tick, 30000);
document.addEventListener("visibilitychange", () => {
  if (document.hidden) return;
  if (isOpenNow(now()) && isPast(state, now())) change({ ...now(), followNow: true });
  else tick();
});

startState();
renderChecked();
render();
$("days").querySelector('[aria-pressed="true"]').scrollIntoView({ block: "nearest", inline: "center" });
