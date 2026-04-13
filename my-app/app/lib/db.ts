import sqlite3 from 'sqlite3';
import { open, Database as SqliteDatabase } from 'sqlite';
import path from 'path';

let dbInstance: SqliteDatabase | null = null;

// Prevent Next.js/Node.js process from crashing on uncaught exceptions
if (typeof process !== 'undefined') {
  process.on('uncaughtException', (err) => {
    console.error('⚡ [CRITICAL] Uncaught Exception:', err);
  });

  process.on('unhandledRejection', (reason, promise) => {
    console.error('⚡ [CRITICAL] Unhandled Rejection at:', promise, 'reason:', reason);
  });
}

export async function getDb(): Promise<SqliteDatabase> {
  if (dbInstance) return dbInstance;
  
  try {
    // Vercel only allows writing to /tmp folder. Data here is ephemeral and will be lost!
    const isVercel = process.env.VERCEL === '1';
    const dbPath = path.join(isVercel ? '/tmp' : process.cwd(), 'chat_database.sqlite');
    
    dbInstance = await open({
      filename: dbPath,
      driver: sqlite3.Database
    });

    // Run DB migrations
    await dbInstance.exec(`
      CREATE TABLE IF NOT EXISTS threads (
        id TEXT PRIMARY KEY,
        name TEXT,
        avatar TEXT,
        updatedAt INTEGER
      );
      
      CREATE TABLE IF NOT EXISTS messages (
        id TEXT PRIMARY KEY,
        threadId TEXT,
        senderId TEXT,
        text TEXT,
        timestamp INTEGER,
        isMe BOOLEAN,
        FOREIGN KEY (threadId) REFERENCES threads(id)
      );
    `);
    // Thêm cột senderName nếu chưa có (migration mềm)
    try {
      await dbInstance.exec(`ALTER TABLE messages ADD COLUMN senderName TEXT;`);
    } catch (e) {
      // Bỏ qua nếu cột đã tồn tại
    }
    
    return dbInstance;
  } catch (err: any) {
    console.error('⚡ [DB Init Error]:', err.message);
    throw err;
  }
}

export async function createThreadIfNotExists(threadId: string, name: string = 'Unknown', avatar: string = '') {
  try {
    if (!threadId || typeof threadId !== 'string') throw new Error('Invalid threadId');
    const db = await getDb();
    
    const ts = Date.now();
    await db.run(
      `INSERT INTO threads (id, name, avatar, updatedAt) VALUES (?, ?, ?, ?)
       ON CONFLICT(id) DO UPDATE SET updatedAt = excluded.updatedAt`,
      [threadId, name, avatar, ts]
    );
  } catch (err: any) {
    console.error('⚡ [DB Thread Error]:', err.message);
    // Return graceful fallback rather than crash
  }
}

export async function insertMessage(msg: { id: string, threadId: string, senderId: string, senderName?: string, text: string, isMe: boolean }) {
  try {
    // Validate inputs
    if (!msg.id || typeof msg.id !== 'string') throw new Error('Invalid message id');
    if (!msg.threadId || typeof msg.threadId !== 'string') throw new Error('Invalid threadId');
    if (!msg.text || typeof msg.text !== 'string') throw new Error('Invalid text');

    const db = await getDb();
    const ts = Date.now();

    await db.run(
      `INSERT INTO messages (id, threadId, senderId, senderName, text, timestamp, isMe) VALUES (?, ?, ?, ?, ?, ?, ?)
       ON CONFLICT(id) DO NOTHING`,
      [msg.id, msg.threadId, msg.senderId || 'unknown', msg.senderName || '', msg.text, ts, msg.isMe ? 1 : 0]
    );
  } catch (err: any) {
    console.error('⚡ [DB Message Error]:', err.message);
  }
}
