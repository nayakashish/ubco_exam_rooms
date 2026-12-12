// Run with: node --test tests/logic.test.js
const test = require("node:test");
const assert = require("node:assert/strict");
const logic = require("../src/exam_rooms/static/logic.js");

const DAY = "2026-12-14";
const exam = (start, courses = ["X 1"]) => ({ blocked: start - 20, start, end: start + 150, courses });
const data = {
  dayStart: 480, dayEnd: 1320,
  rooms: ["ART 1", "LIB 1", "LIB 2"],
  exams: [
    { course: "COSC_O 111.001", start: `${DAY}T15:30`, room: "LIB 1" },
    { course: "COSC_O 111.001", start: `${DAY}T15:30`, room: "LIB 2" },
    { course: "ANTH_O 100.001", start: `${DAY}T19:00`, room: "ONLINE EXAM" },
    { course: "MATH_O 100.001", start: `${DAY}T08:30`, room: "ART 1" },
  ],
  days: {
    [DAY]: {
      "ART 1": { free: [[480, 1320]], exams: [] },
      "LIB 1": { free: [[480, 700], [870, 1320]], exams: [exam(720)] },
      "LIB 2": { free: [[480, 910], [1080, 1320]], exams: [exam(930)] },
    },
  },
};
const rooms = (found) => found.map((item) => item.room);

test("finds rooms that last long enough", () => {
  assert.deepEqual(rooms(logic.findRooms(data, { day: DAY, time: 600, until: 720 })), ["ART 1", "LIB 2"]);
  assert.deepEqual(rooms(logic.findRooms(data, { day: DAY, time: 700 })), ["ART 1", "LIB 2"]);
  assert.deepEqual(rooms(logic.findRooms(data, { day: DAY, time: 600, skip: ["ART 1"] })), ["LIB 1", "LIB 2"]);
});

test("a room with no later exam is never too short", () => {
  assert.equal(logic.findRooms(data, { day: DAY, time: 1200, until: 1440 }).length, 3);
});

test("warns just after an exam only", () => {
  assert.equal(logic.freeAt(data, DAY, "LIB 1", 875).stillClearing, true);
  assert.equal(logic.freeAt(data, DAY, "LIB 1", 885).stillClearing, false);
  assert.equal(logic.freeAt(data, DAY, "LIB 1", 480).stillClearing, false);
});

test("stars first, then longest", () => {
  const found = logic.findRooms(data, { day: DAY, time: 600 });
  assert.deepEqual(rooms(logic.sortRooms(found, [])), ["ART 1", "LIB 2", "LIB 1"]);
  assert.deepEqual(rooms(logic.sortRooms(found, ["LIB 1"])), ["LIB 1", "ART 1", "LIB 2"]);
});

test("backup prefers the same building", () => {
  const found = logic.findRooms(data, { day: DAY, time: 600 });
  assert.equal(logic.backupFor({ room: "LIB 1" }, found).room, "LIB 2");
  assert.equal(logic.backupFor({ room: "ART 1" }, [found[0]]), null);
});

test("matches courses as people type them", () => {
  for (const text of ["cosc 111", "COSC111", "COSC_O 111.001"]) {
    assert.deepEqual(logic.matchCourses(data, text), ["COSC_O 111.001"]);
  }
  assert.deepEqual(logic.matchCourses(data, "co"), []);
  assert.deepEqual(logic.matchCourses(data, "zzz 100"), []);
});

const myExams = logic.examsFor(data, data.exams.map((item) => item.course));
const [early, inPerson, online] = myExams;

test("searches around my exams", () => {
  const dayBefore = { day: "2026-12-13", time: 600 };
  assert.equal(logic.searchForExam(data, early, dayBefore), null);
  assert.deepEqual(inPerson.rooms, ["LIB 1", "LIB 2"]);
  assert.deepEqual(logic.searchForExam(data, inPerson, dayBefore), { day: DAY, time: 750, leave: 910, building: "LIB" });
  assert.deepEqual(logic.searchForExam(data, online, dayBefore), { day: DAY, time: 1110, leave: 1290, building: "" });
});

test("on the day, searches from now and stops when it is too late", () => {
  assert.equal(logic.searchForExam(data, inPerson, { day: DAY, time: 675 }).time, 675);
  assert.equal(logic.searchForExam(data, inPerson, { day: DAY, time: 915 }), null);
  assert.equal(logic.searchForExam(data, online, { day: DAY, time: 1140 }), null);
  assert.equal(logic.searchForExam(data, online, { day: "2026-12-15", time: 600 }), null);
});

test("a course listed twice in one room shows it once", () => {
  const twice = { exams: [data.exams[0], data.exams[0]] };
  assert.deepEqual(logic.examsFor(twice, ["COSC_O 111.001"])[0].rooms, ["LIB 1"]);
});

test("leave by whichever comes first: room, my exam or my plan", () => {
  const pin = { room: "LIB 1", day: DAY, start: 600, until: null };
  assert.equal(logic.leaveBy(data, pin, myExams).end, 700);
  assert.equal(logic.leaveBy(data, { ...pin, until: 660 }, myExams).why, "plan");
  const mine = logic.leaveBy(data, { ...pin, room: "ART 1" }, myExams);
  assert.deepEqual([mine.end, mine.why, mine.exam.course], [910, "mine", "COSC_O 111.001"]);
  assert.equal(logic.leaveBy(data, { ...pin, room: "ART 1" }, [online]).end, null);
  assert.equal(logic.leaveBy(data, { ...pin, start: 720 }, []), null);
});

test("formats times", () => {
  assert.equal(logic.formatTime(720), "12:00 PM");
  assert.equal(logic.formatTime(490), "8:10 AM");
  assert.equal(logic.formatLength(130), "2h 10m");
});

test("calendar event ends when the room must be empty", () => {
  const file = logic.calendarFile({ room: "LIB 1", day: DAY, start: 480, end: 700 });
  assert.match(file, /DTSTART:20261214T080000\r\nDTEND:20261214T114000/);
});
