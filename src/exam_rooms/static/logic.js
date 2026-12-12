// Questions about the schedule. No page access here, so it can be tested with Node.

const GOOD_STAY = 60;
const STILL_CLEARING = 15;
const EXAM_MINUTES = 150;
const WALK = 20;
const WORTH_IT = 30;

const building = (room) => room.split(" ")[0];

function formatTime(minutes) {
  const hour = Math.floor(minutes / 60);
  return `${(hour + 11) % 12 + 1}:${String(minutes % 60).padStart(2, "0")} ${hour < 12 ? "AM" : "PM"}`;
}

function formatLength(minutes) {
  const hours = Math.floor(minutes / 60);
  return [hours && `${hours}h`, minutes % 60 && `${minutes % 60}m`].filter(Boolean).join(" ") || "0m";
}

/** The free stretch of `room` that covers `time`, or null. */
function freeAt(data, day, room, time) {
  const { free, exams } = data.days[day][room];
  const window = free.find(([start, end]) => start <= time && time < end);
  if (!window) return null;
  const [start, end] = window;
  return {
    room,
    start,
    end,
    left: end - time,
    nextExam: exams.find((exam) => exam.start >= end) ?? null,
    noExamsToday: exams.length === 0,
    stillClearing: time - start < STILL_CLEARING && exams.some((exam) => exam.end === start),
  };
}

/** Free rooms that last until `until`. A room with no later exam always lasts. */
function findRooms(data, { day, time, until = time, skip = [] }) {
  return data.rooms
    .filter((room) => !skip.includes(room))
    .map((room) => freeAt(data, day, room, time))
    .filter((found) => found && (!found.nextExam || found.end >= until));
}

function sortRooms(found, starred) {
  const rank = (item) => (starred.includes(item.room) ? 0 : 1);
  return [...found].sort((a, b) => rank(a) - rank(b) || b.end - a.end || a.room.localeCompare(b.room));
}

/** Another room to try if `item` is locked: same building first, then longest free. */
function backupFor(item, found) {
  const near = (other) => (building(other.room) === building(item.room) ? 0 : 1);
  const others = found.filter((other) => other.room !== item.room);
  return others.sort((a, b) => near(a) - near(b) || b.end - a.end || a.room.localeCompare(b.room))[0] ?? null;
}

const courseName = (course) => course.replace("_O", "").replace("_", " ");
const courseKey = (text) => text.toUpperCase().replace(/_O\b/, "").replace(/[^A-Z0-9]/g, "");

function matchCourses(data, text) {
  const key = courseKey(text);
  if (key.length < 3) return [];
  const courses = [...new Set(data.exams.map((exam) => exam.course))];
  return courses.filter((course) => courseKey(course.replace("_O", "")).startsWith(key));
}

/** One entry per course with all of its rooms, in date order. */
function examsFor(data, courses) {
  const found = new Map();
  for (const exam of data.exams.filter((exam) => courses.includes(exam.course))) {
    const key = exam.course + exam.start;
    const [day, clock] = exam.start.split("T");
    const [hour, minute] = clock.split(":").map(Number);
    if (!found.has(key)) found.set(key, { course: exam.course, day, start: hour * 60 + minute, rooms: [] });
    const { rooms } = found.get(key);
    if (!rooms.includes(exam.room)) rooms.push(exam.room);
  }
  return [...found.values()].sort((a, b) => a.day.localeCompare(b.day) || a.start - b.start);
}

const isOnline = (exam) => exam.rooms.some((room) => room.toUpperCase().includes("ONLINE"));

/**
 * Where to search for one of my exams: before it, or during it when it is online.
 * Null when the exam has started or there is too little time before it.
 */
function searchForExam(data, exam, now, before = 180) {
  const today = exam.day === now.day;
  if (exam.day < now.day || (today && exam.start <= now.time)) return null;
  const earliest = Math.max(data.dayStart, today ? now.time : 0);
  if (isOnline(exam)) {
    return { day: exam.day, time: Math.max(earliest, exam.start - 30), leave: exam.start + EXAM_MINUTES, building: "" };
  }
  const leave = exam.start - WALK;
  const time = today ? earliest : Math.max(earliest, exam.start - before);
  if (leave - time < WORTH_IT) return null;
  const near = new Set(exam.rooms.map(building));
  const [only] = near;
  const known = near.size === 1 && data.rooms.some((room) => building(room) === only);
  return { day: exam.day, time, leave, building: known ? only : "" };
}

/**
 * When I have to leave the room I picked: the next exam in it, my own exam, or my planned time,
 * whichever is first. `end` is null if nothing makes me leave. Null if the room is no longer free.
 */
function leaveBy(data, { room, day, start, until }, myExams) {
  const found = data.days[day]?.[room] && freeAt(data, day, room, start);
  if (!found) return null;
  const limits = [{ end: null, why: "" }];
  if (found.nextExam) limits.push({ end: found.end, why: "room" });
  if (until) limits.push({ end: until, why: "plan" });
  for (const exam of myExams) {
    if (exam.day === day && exam.start > start && !isOnline(exam)) {
      limits.push({ end: Math.max(start, exam.start - WALK), why: "mine", exam });
    }
  }
  return limits.sort((a, b) => (a.end ?? Infinity) - (b.end ?? Infinity))[0];
}

function calendarFile({ room, day, start, end }) {
  const stamp = (minutes) =>
    `${day.replaceAll("-", "")}T${String(Math.floor(minutes / 60)).padStart(2, "0")}${String(minutes % 60).padStart(2, "0")}00`;
  return [
    "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//exam-rooms//EN", "BEGIN:VEVENT",
    `UID:${stamp(start)}-${room.replace(" ", "")}@exam-rooms`, `DTSTAMP:${stamp(start)}Z`,
    `DTSTART:${stamp(start)}`, `DTEND:${stamp(end)}`,
    `SUMMARY:Study in ${room} (leave by ${formatTime(end)})`, `LOCATION:${room}`,
    "BEGIN:VALARM", "ACTION:DISPLAY", `DESCRIPTION:Leave ${room} by ${formatTime(end)}`, "TRIGGER;RELATED=END:-PT10M",
    "END:VALARM", "END:VEVENT", "END:VCALENDAR", "",
  ].join("\r\n");
}

if (typeof module !== "undefined") {
  module.exports = {
    backupFor, calendarFile, examsFor, findRooms, formatLength, formatTime, freeAt, leaveBy, matchCourses, searchForExam, sortRooms,
  };
}
