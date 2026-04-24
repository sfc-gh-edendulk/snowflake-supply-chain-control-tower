import snowflake from "snowflake-sdk";
import fs from "fs";

snowflake.configure({ logLevel: "ERROR" });

let connection: snowflake.Connection | null = null;
let cachedToken: string | null = null;

function getOAuthToken(): string | null {
  const tokenPath = "/snowflake/session/token";
  try {
    if (fs.existsSync(tokenPath)) {
      return fs.readFileSync(tokenPath, "utf8");
    }
  } catch {}
  return null;
}

function getConfig(): snowflake.ConnectionOptions {
  const base = {
    account: process.env.SNOWFLAKE_ACCOUNT || "<YOUR_SNOWFLAKE_ACCOUNT>",
    warehouse: process.env.SNOWFLAKE_WAREHOUSE || "COMPUTE_WH",
    database: process.env.SNOWFLAKE_DATABASE || "ANALYTICS",
    schema: process.env.SNOWFLAKE_SCHEMA || "CORTEX_APPS",
  };

  const spcsToken = getOAuthToken();
  if (spcsToken) {
    return { ...base, host: process.env.SNOWFLAKE_HOST, token: spcsToken, authenticator: "OAUTH" };
  }

  return {
    ...base,
    username: process.env.SNOWFLAKE_USER || "<YOUR_SNOWFLAKE_USER>",
    password: process.env.SNOWFLAKE_PAT || "",
  };
}

async function getConnection(): Promise<snowflake.Connection> {
  const spcsToken = getOAuthToken();
  if (connection && (!spcsToken || spcsToken === cachedToken)) return connection;
  if (connection) connection.destroy(() => {});

  const conn = snowflake.createConnection(getConfig());
  await new Promise<void>((resolve, reject) => {
    conn.connect((err) => { if (err) reject(err); else resolve(); });
  });
  connection = conn;
  cachedToken = spcsToken;
  return connection;
}

export async function query<T>(sql: string, retries = 1): Promise<T[]> {
  try {
    const conn = await getConnection();
    return await new Promise<T[]>((resolve, reject) => {
      conn.execute({
        sqlText: sql,
        complete: (err, _stmt, rows) => { if (err) reject(err); else resolve((rows || []) as T[]); },
      });
    });
  } catch (err) {
    console.error("Query error:", (err as Error).message);
    if (retries > 0) { connection = null; return query(sql, retries - 1); }
    throw err;
  }
}
