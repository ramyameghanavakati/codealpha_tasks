const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const express = require("express");
const cors = require("cors");

const app = express();
const PORT = Number(process.env.PORT) || 3000;
const DATA_FILE = path.join(__dirname, "data.json");
const TOKEN_TTL = 30 * 24 * 60 * 60 * 1000;
const POST_TTL = 24 * 60 * 60 * 1000;
const MOODS = ["Chill", "Grind", "Travel", "Chaos"];

app.use(cors());
app.use(express.json({ limit: "20kb" }));
app.use(express.static(path.join(__dirname, "public")));

function hashPassword(password, salt) {
  const actualSalt = salt || crypto.randomBytes(16).toString("hex");
  const hash = crypto.scryptSync(password, actualSalt, 64).toString("hex");
  return { salt: actualSalt, hash };
}

function createSeedData() {
  const now = Date.now();
  const people = [
    { id: "user_maya", username: "maya.moves", bio: "Collecting little moments and big skies.", mood: "Travel" },
    { id: "user_jules", username: "jules.jpg", bio: "Somewhere between a coffee and a camera roll.", mood: "Chill" },
    { id: "user_ari", username: "ari.builds", bio: "Making things, breaking things, learning loudly.", mood: "Grind" },
    { id: "user_sam", username: "sam.afterhours", bio: "A little bit of everything, usually at 2am.", mood: "Chaos" },
    { id: "user_nia", username: "nia.notes", bio: "Finding the good light, wherever I land.", mood: "Travel" }
  ];
  const users = people.map((person) => ({
    id: person.id,
    username: person.username,
    passwordSalt: "",
    passwordHash: "",
    bio: person.bio,
    createdAt: new Date(now - 30 * 86400000).toISOString()
  }));
  const samples = [
    ["user_maya", "First light in Lisbon, no plans and nowhere to be. 🌤️", "Travel", 2],
    ["user_jules", "Today’s agenda: slow coffee, softer playlist, absolutely no rush.", "Chill", 5],
    ["user_ari", "That tiny bug I chased all morning? One missing semicolon. We move.", "Grind", 8],
    ["user_sam", "Said I’d have a quiet night. Somehow we’re watching sunrise at the pier.", "Chaos", 11],
    ["user_nia", "Window seat views never get old. Next stop: wherever the train goes.", "Travel", 14],
    ["user_ari", "Shipped the first version. It’s scrappy, it’s real, it’s out there. ✨", "Grind", 17],
    ["user_jules", "A book, a blanket, and the kind of rain that makes the whole city exhale.", "Chill", 20]
  ];
  const posts = samples.map(([userId, text, mood, hoursAgo], index) => {
    const createdAt = now - hoursAgo * 60 * 60 * 1000;
    return {
      id: `post_seed_${index + 1}`,
      userId,
      text,
      mood,
      createdAt: new Date(createdAt).toISOString(),
      expiresAt: new Date(createdAt + POST_TTL).toISOString()
    };
  });
  return {
    users,
    posts,
    comments: [
      { id: "comment_seed_1", postId: "post_seed_1", userId: "user_jules", text: "Adding this to my someday list 🧡", createdAt: new Date(now - 60 * 60 * 1000).toISOString() },
      { id: "comment_seed_2", postId: "post_seed_1", userId: "user_nia", text: "The light there is unreal!", createdAt: new Date(now - 50 * 60 * 1000).toISOString() },
      { id: "comment_seed_3", postId: "post_seed_3", userId: "user_sam", text: "The semicolon wins again 😂", createdAt: new Date(now - 2 * 60 * 60 * 1000).toISOString() },
      { id: "comment_seed_4", postId: "post_seed_5", userId: "user_maya", text: "Train window seat club 🚆", createdAt: new Date(now - 4 * 60 * 60 * 1000).toISOString() }
    ],
    likes: [
      { postId: "post_seed_1", userId: "user_jules" },
      { postId: "post_seed_1", userId: "user_nia" },
      { postId: "post_seed_2", userId: "user_maya" },
      { postId: "post_seed_3", userId: "user_sam" },
      { postId: "post_seed_3", userId: "user_nia" },
      { postId: "post_seed_5", userId: "user_maya" },
      { postId: "post_seed_6", userId: "user_jules" },
      { postId: "post_seed_7", userId: "user_sam" }
    ],
    follows: [
      { followerId: "user_maya", followingId: "user_jules" },
      { followerId: "user_jules", followingId: "user_maya" },
      { followerId: "user_ari", followingId: "user_sam" },
      { followerId: "user_nia", followingId: "user_maya" },
      { followerId: "user_sam", followingId: "user_ari" }
    ],
    sessions: []
  };
}

function saveData(data) {
  const temporary = `${DATA_FILE}.${process.pid}.tmp`;
  fs.writeFileSync(temporary, JSON.stringify(data, null, 2));
  fs.renameSync(temporary, DATA_FILE);
}

function loadData() {
  if (!fs.existsSync(DATA_FILE)) {
    const seeded = createSeedData();
    saveData(seeded);
    return seeded;
  }
  const data = JSON.parse(fs.readFileSync(DATA_FILE, "utf8"));
  for (const key of ["users", "posts", "comments", "likes", "follows", "sessions"]) {
    if (!Array.isArray(data[key])) data[key] = [];
  }
  return data;
}

let data;
try {
  data = loadData();
} catch (error) {
  console.error("Could not load data.json:", error);
  process.exit(1);
}

function persist() {
  saveData(data);
}

function pruneExpired() {
  const expiredIds = new Set(
    data.posts.filter((post) => Date.parse(post.expiresAt) <= Date.now()).map((post) => post.id)
  );
  if (expiredIds.size) {
    data.posts = data.posts.filter((post) => !expiredIds.has(post.id));
    data.comments = data.comments.filter((comment) => !expiredIds.has(comment.postId));
    data.likes = data.likes.filter((like) => !expiredIds.has(like.postId));
    persist();
  }
  const now = Date.now();
  const sessions = data.sessions.filter((session) => Date.parse(session.expiresAt) > now);
  if (sessions.length !== data.sessions.length) {
    data.sessions = sessions;
    persist();
  }
}

function publicUser(user, viewerId) {
  return {
    id: user.id,
    username: user.username,
    bio: user.bio,
    followerCount: data.follows.filter((follow) => follow.followingId === user.id).length,
    followingCount: data.follows.filter((follow) => follow.followerId === user.id).length,
    isFollowing: Boolean(viewerId && data.follows.some(
      (follow) => follow.followerId === viewerId && follow.followingId === user.id
    ))
  };
}

function shapePost(post, viewerId) {
  const author = data.users.find((user) => user.id === post.userId);
  if (!author) return null;
  return {
    ...post,
    author: { id: author.id, username: author.username, bio: author.bio },
    likeCount: data.likes.filter((like) => like.postId === post.id).length,
    commentCount: data.comments.filter((comment) => comment.postId === post.id).length,
    liked: Boolean(viewerId && data.likes.some((like) => like.postId === post.id && like.userId === viewerId)),
    isOwner: Boolean(viewerId && viewerId === post.userId)
  };
}

function requireAuth(req, res, next) {
  pruneExpired();
  const token = (req.get("authorization") || "").replace(/^Bearer\s+/i, "");
  const session = data.sessions.find((item) => item.token === token);
  const user = session && data.users.find((item) => item.id === session.userId);
  if (!user || Date.parse(session.expiresAt) <= Date.now()) {
    return res.status(401).json({ error: "Please sign in to continue." });
  }
  req.user = user;
  req.session = session;
  next();
}

function optionalAuth(req, res, next) {
  const token = (req.get("authorization") || "").replace(/^Bearer\s+/i, "");
  const session = data.sessions.find((item) => item.token === token && Date.parse(item.expiresAt) > Date.now());
  req.user = session ? data.users.find((item) => item.id === session.userId) : null;
  next();
}

function validText(value, maxLength) {
  return typeof value === "string" && value.trim().length > 0 && value.trim().length <= maxLength;
}

function createSession(user) {
  const session = {
    token: crypto.randomBytes(32).toString("hex"),
    userId: user.id,
    expiresAt: new Date(Date.now() + TOKEN_TTL).toISOString()
  };
  data.sessions.push(session);
  persist();
  return { token: session.token, user: publicUser(user, user.id) };
}

app.get("/api/health", (_req, res) => res.json({ ok: true }));

app.post("/api/auth/register", (req, res) => {
  const username = typeof req.body.username === "string" ? req.body.username.trim().toLowerCase() : "";
  const password = req.body.password;
  if (!/^[a-z0-9_.]{3,20}$/.test(username)) {
    return res.status(400).json({ error: "Username must be 3–20 characters: letters, numbers, dots, or underscores." });
  }
  if (typeof password !== "string" || password.length < 8 || password.length > 128) {
    return res.status(400).json({ error: "Password must be between 8 and 128 characters." });
  }
  if (data.users.some((user) => user.username.toLowerCase() === username)) {
    return res.status(409).json({ error: "That username is already taken." });
  }
  const credentials = hashPassword(password);
  const user = {
    id: `user_${crypto.randomUUID()}`,
    username,
    passwordSalt: credentials.salt,
    passwordHash: credentials.hash,
    bio: "New here. Catching the moment.",
    createdAt: new Date().toISOString()
  };
  data.users.push(user);
  res.status(201).json(createSession(user));
});

app.post("/api/auth/login", (req, res) => {
  const username = typeof req.body.username === "string" ? req.body.username.trim().toLowerCase() : "";
  const user = data.users.find((item) => item.username.toLowerCase() === username);
  if (!user || !user.passwordSalt || !user.passwordHash) {
    return res.status(401).json({ error: "Username or password is incorrect." });
  }
  const candidate = hashPassword(req.body.password || "", user.passwordSalt).hash;
  const actual = Buffer.from(user.passwordHash, "hex");
  const supplied = Buffer.from(candidate, "hex");
  if (actual.length !== supplied.length || !crypto.timingSafeEqual(actual, supplied)) {
    return res.status(401).json({ error: "Username or password is incorrect." });
  }
  res.json(createSession(user));
});

app.post("/api/auth/logout", requireAuth, (req, res) => {
  data.sessions = data.sessions.filter((session) => session.token !== req.session.token);
  persist();
  res.json({ ok: true });
});

app.get("/api/bootstrap", optionalAuth, (req, res) => {
  pruneExpired();
  res.json({
    me: req.user ? publicUser(req.user, req.user.id) : null,
    moods: MOODS,
    stats: { pulseCount: data.posts.length, memberCount: data.users.length }
  });
});

app.get("/api/posts", optionalAuth, (req, res) => {
  pruneExpired();
  const feed = req.query.feed === "following" && req.user ? "following" : "all";
  const mood = MOODS.includes(req.query.mood) ? req.query.mood : "";
  const followedIds = new Set(
    data.follows.filter((follow) => follow.followerId === (req.user && req.user.id))
      .map((follow) => follow.followingId)
  );
  const posts = data.posts
    .filter((post) => Date.parse(post.expiresAt) > Date.now())
    .filter((post) => feed !== "following" || (req.user && followedIds.has(post.userId)))
    .filter((post) => !mood || post.mood === mood)
    .sort((a, b) => Date.parse(b.createdAt) - Date.parse(a.createdAt))
    .map((post) => shapePost(post, req.user && req.user.id))
    .filter(Boolean);
  res.json({ posts, feed });
});

app.get("/api/users/:username", optionalAuth, (req, res) => {
  pruneExpired();
  const user = data.users.find((item) => item.username.toLowerCase() === req.params.username.toLowerCase());
  if (!user) return res.status(404).json({ error: "User not found." });
  const profile = publicUser(user, req.user && req.user.id);
  profile.posts = data.posts
    .filter((post) => post.userId === user.id && Date.parse(post.expiresAt) > Date.now())
    .sort((a, b) => Date.parse(b.createdAt) - Date.parse(a.createdAt))
    .map((post) => shapePost(post, req.user && req.user.id));
  res.json(profile);
});

app.post("/api/posts", requireAuth, (req, res) => {
  const text = typeof req.body.text === "string" ? req.body.text.trim() : "";
  const mood = req.body.mood;
  if (!validText(text, 500)) return res.status(400).json({ error: "A pulse must be between 1 and 500 characters." });
  if (!MOODS.includes(mood)) return res.status(400).json({ error: "Choose a valid mood." });
  const createdAt = new Date();
  const post = {
    id: `post_${crypto.randomUUID()}`,
    userId: req.user.id,
    text,
    mood,
    createdAt: createdAt.toISOString(),
    expiresAt: new Date(createdAt.getTime() + POST_TTL).toISOString()
  };
  data.posts.push(post);
  persist();
  res.status(201).json(shapePost(post, req.user.id));
});

app.delete("/api/posts/:id", requireAuth, (req, res) => {
  const post = data.posts.find((item) => item.id === req.params.id);
  if (!post) return res.status(404).json({ error: "Pulse not found or already expired." });
  if (post.userId !== req.user.id) return res.status(403).json({ error: "You can only delete your own pulses." });
  data.posts = data.posts.filter((item) => item.id !== post.id);
  data.comments = data.comments.filter((comment) => comment.postId !== post.id);
  data.likes = data.likes.filter((like) => like.postId !== post.id);
  persist();
  res.json({ ok: true });
});

app.get("/api/posts/:id/comments", optionalAuth, (req, res) => {
  pruneExpired();
  const post = data.posts.find((item) => item.id === req.params.id && Date.parse(item.expiresAt) > Date.now());
  if (!post) return res.status(404).json({ error: "Pulse not found or already expired." });
  const comments = data.comments
    .filter((comment) => comment.postId === post.id)
    .sort((a, b) => Date.parse(a.createdAt) - Date.parse(b.createdAt))
    .map((comment) => {
      const author = data.users.find((user) => user.id === comment.userId);
      return author && { ...comment, author: { id: author.id, username: author.username } };
    }).filter(Boolean);
  res.json(comments);
});

app.post("/api/posts/:id/comments", requireAuth, (req, res) => {
  pruneExpired();
  const post = data.posts.find((item) => item.id === req.params.id);
  if (!post) return res.status(404).json({ error: "Pulse not found or already expired." });
  if (!validText(req.body.text, 280)) return res.status(400).json({ error: "A comment must be between 1 and 280 characters." });
  const comment = {
    id: `comment_${crypto.randomUUID()}`,
    postId: post.id,
    userId: req.user.id,
    text: req.body.text.trim(),
    createdAt: new Date().toISOString()
  };
  data.comments.push(comment);
  persist();
  res.status(201).json({ ...comment, author: { id: req.user.id, username: req.user.username } });
});

app.post("/api/posts/:id/like", requireAuth, (req, res) => {
  pruneExpired();
  if (!data.posts.some((post) => post.id === req.params.id)) {
    return res.status(404).json({ error: "Pulse not found or already expired." });
  }
  const existing = data.likes.findIndex((like) => like.postId === req.params.id && like.userId === req.user.id);
  const liked = existing < 0;
  if (liked) data.likes.push({ postId: req.params.id, userId: req.user.id });
  else data.likes.splice(existing, 1);
  persist();
  res.json({ liked, likeCount: data.likes.filter((like) => like.postId === req.params.id).length });
});

app.post("/api/users/:id/follow", requireAuth, (req, res) => {
  const target = data.users.find((user) => user.id === req.params.id);
  if (!target) return res.status(404).json({ error: "User not found." });
  if (target.id === req.user.id) return res.status(400).json({ error: "You can’t follow yourself." });
  const existing = data.follows.findIndex(
    (follow) => follow.followerId === req.user.id && follow.followingId === target.id
  );
  const following = existing < 0;
  if (following) data.follows.push({ followerId: req.user.id, followingId: target.id });
  else data.follows.splice(existing, 1);
  persist();
  res.json({
    following,
    followerCount: data.follows.filter((follow) => follow.followingId === target.id).length,
    followingCount: data.follows.filter((follow) => follow.followerId === target.id).length
  });
});

app.use((error, _req, res, _next) => {
  console.error("Request failed:", error);
  res.status(500).json({ error: "Something went wrong. Please try again." });
});

app.listen(PORT, () => {
  console.log(`Pulse24 is live at http://localhost:${PORT}`);
});
