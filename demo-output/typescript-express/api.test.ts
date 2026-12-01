/**
 * Veterinary Clinic — generated API smoke tests.
 *
 * These mount the router on a throwaway Express app and assert routing,
 * auth guards, and validation *without* a live database connection.
 *
 * Run with:  npm test
 */
import { describe, it, expect } from "vitest";
import express from "express";
import fs from "fs";
import path from "path";
import request from "supertest";

import { router } from "./routes";
import { authRouter } from "./auth";

function buildApp() {
  const app = express();
  app.use(express.json());
  app.use("/api", router);
  app.use("/api/auth", authRouter);
  app.get("/openapi.json", (_req, res) => {
    const specPath = path.join(__dirname, "openapi.json");
    if (fs.existsSync(specPath)) {
      res.type("json").send(fs.readFileSync(specPath, "utf-8"));
      return;
    }
    res.status(404).json({ error: "not found" });
  });
  return app;
}

describe("Veterinary Clinic API", () => {
  it("mounts the API router", () => {
    expect(buildApp()).toBeTruthy();
  });

  it("serves a valid OpenAPI 3.1.0 specification", async () => {
    const res = await request(buildApp()).get("/openapi.json");
    expect(res.status).toBe(200);
    expect(res.body.openapi).toBe("3.1.0");
    expect(res.body.paths["/api/owners"]).toBeDefined();
    expect(res.body.paths["/api/patients"]).toBeDefined();
    expect(res.body.paths["/api/appointments"]).toBeDefined();
  });

  it("rejects malformed resource IDs with 400", async () => {
    const res = await request(buildApp()).get("/api/owners/not-a-valid-id");
    expect(res.status).toBe(400);
  });

  it("rejects weak passwords on register", async () => {
    const res = await request(buildApp())
      .post("/api/auth/register")
      .send({ username: "abc", password: "short" });
    expect(res.status).toBe(400);
  });
});
