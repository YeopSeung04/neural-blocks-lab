import assert from "node:assert/strict";
import { EducationApi, EducationApiError } from "./education-api.mjs";

function response(status, payload) {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => JSON.stringify(payload),
  };
}

const requests = [];
const queue = [
  response(200, {
    user: { id: "user_1", displayName: "Admin", role: "admin" },
    tenant: { id: "tenant_1", name: "Test University" },
    csrfToken: "csrf-token",
  }),
  response(200, { status: "verified" }),
  response(201, {
    course: { id: "course_1", code: "AI101", joinCode: "JOIN123" },
  }),
  response(200, {
    members: [{ id: "user_1", displayName: "Admin", courseRole: "instructor" }],
  }),
  response(201, {
    invitation: { id: "invite_1", email: "professor@example.edu" },
  }),
  response(200, {
    provider: { id: "provider_1", enabled: false },
  }),
  response(200, {
    service: { connected: true, nrps: { available: true } },
  }),
  response(200, {
    job: {
      id: "job_roster",
      status: "succeeded",
      result: { received: 12, enrolled: 12 },
    },
  }),
  response(200, {
    job: {
      id: "job_grade",
      status: "succeeded",
      result: { status: "sent", score: 94 },
    },
  }),
  response(200, {
    user: { id: "user_1", displayName: "Admin", mfaEnabled: true },
    csrfToken: "csrf-token",
  }),
  response(200, {
    status: "pending",
    secret: "TOTPSECRET",
    provisioningUri: "otpauth://totp/NeuralBlocks",
  }),
  response(200, {
    status: "enabled",
    recoveryCodes: ["AAAA-BBBB-CCCC"],
  }),
  response(200, {
    status: "disabled",
  }),
  response(202, {
    job: {
      id: "job_provider",
      status: "succeeded",
      result: { ready: true, platform: "Canvas" },
    },
  }),
  response(403, {
    error: { code: "forbidden", message: "Denied" },
  }),
];

const api = new EducationApi(async (path, options) => {
  requests.push({ path, options });
  return queue.shift();
});

await api.me();
await api.verifyEmail("verification-token");
await api.createCourse({ name: "AI", code: "AI101", term: "2026-2" });
await api.listCourseMembers("course_1");
await api.createInvitation({
  email: "professor@example.edu",
  role: "professor",
  courseId: "course_1",
});
await api.updateIdentityProvider("provider_1", { enabled: false });
await api.getLtiCourseService("course_1");
const rosterJob = await api.queueLtiRosterSync("course_1");
const gradeJob = await api.queueLtiGrade("submission_1");
assert.equal((await api.waitForJob(rosterJob)).result.received, 12);
assert.equal((await api.waitForJob(gradeJob)).result.score, 94);
await api.verifyMfa("mfa-challenge", "123456");
await api.setupMfa();
await api.enableMfa("123456");
await api.disableMfa("password-1234", "123456");
const providerJob = await api.queueIdentityProviderCheck("provider_1");
assert.equal(providerJob.result.platform, "Canvas");
assert.equal(requests[1].options.headers["X-CSRF-Token"], undefined);
assert.equal(requests[2].options.headers["X-CSRF-Token"], "csrf-token");
assert.equal(requests[4].options.headers["X-CSRF-Token"], "csrf-token");
assert.equal(requests[5].options.method, "PUT");
assert.equal(requests[5].options.headers["X-CSRF-Token"], "csrf-token");
assert.equal(requests[6].options.method, "GET");
assert.equal(requests[7].options.headers["X-CSRF-Token"], "csrf-token");
assert.equal(requests[8].path, "/api/submissions/submission_1/lti-grade-passback");
assert.equal(requests[9].options.headers["X-CSRF-Token"], undefined);
assert.equal(requests[10].options.headers["X-CSRF-Token"], "csrf-token");
assert.equal(requests[13].path, "/api/admin/identity-providers/provider_1/check");
assert.equal(requests[2].options.credentials, "same-origin");

await assert.rejects(
  () => api.joinCourse("WRONG"),
  (error) => {
    assert.ok(error instanceof EducationApiError);
    assert.equal(error.status, 403);
    assert.equal(error.code, "forbidden");
    assert.equal(error.message, "Denied");
    return true;
  },
);

console.log("Education API client tests passed");
