import os
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Optional, AsyncIterator

import asyncpg
from fastmcp import FastMCP, Context
from pydantic import Field

# Constants
DEFAULT_QUERY_LIMIT = 100
DEFAULT_SCHEMA = "public"

# Define our own PromptMessage class if the MCP one isn't available
@dataclass
class PromptMessage:
    content: str
    role: Optional[str] = "user"

# Database context class
@dataclass
class DbContext:
    pool: asyncpg.Pool
    schema: str

# Database connection lifecycle manager
@asynccontextmanager
async def db_lifespan(server: FastMCP) -> AsyncIterator[DbContext]:
    """Manage database connection lifecycle"""
    # Initialize DB connection from environment variables
    # 建议：如果您是在 Docker 互联，可能需要将 localhost 改为 host.docker.internal 或者服务名，视具体网络而定
    dsn = os.environ.get("DSN", "postgresql://sparkx:123123@localhost:5432/sparkx")
    schema = os.environ.get("SCHEMA", DEFAULT_SCHEMA)
    pool = await asyncpg.create_pool(dsn)
    try:
        yield DbContext(pool=pool, schema=schema)
    finally:
        # Clean up
        await pool.close()

# Create server with database lifecycle management
mcp = FastMCP(
    "SQL Database Server",
    # dependencies=["asyncpg", "pydantic"],
    lifespan=db_lifespan
)

@mcp.tool()
async def test_connection(ctx: Context) -> str:
    """测试数据库连接状态"""
    try:
        pool = ctx.request_context.lifespan_context.pool
        async with pool.acquire() as conn:
            version = await conn.fetchval("SELECT version();")
        return f"连接成功。PostgreSQL 版本: {version}"
    except Exception as e:
        return f"连接失败: {str(e)}"

@mcp.tool()
async def describe_table(table_name: str) -> str:
    """获取特定表的表结构、字段名、数据类型和中文含义""" # 修改：更新描述
    try:
        schema = os.environ.get("SCHEMA", DEFAULT_SCHEMA)
        
        async with db_lifespan(mcp) as db_ctx:
            columns = await get_table_schema_info(db_ctx.pool, schema, table_name)
            
            if not columns:
                return f"在 {schema} 模式下未找到表 '{table_name}'。"
            
            return format_table_schema(table_name, columns)
    except Exception as e:
        return f"获取表结构失败: {str(e)}"

@mcp.tool()
async def execute_query(
    query: str = Field(description="要执行的 SQL 查询 (仅限 SELECT)"),
    limit: int = Field(default=DEFAULT_QUERY_LIMIT, description="返回的最大行数"),
    ctx: Context = None
) -> str:
    """对数据库执行只读 SQL 查询"""
    query = query.strip()
    if not query.lower().startswith("select"):
        return "错误：出于安全原因，仅允许执行 SELECT 查询。"
    
    try:
        pool = ctx.request_context.lifespan_context.pool
        async with pool.acquire() as conn:
            result = await conn.fetch(query)
            
            if not result:
                return "查询执行成功。未返回任何行。"
                
            columns = [k for k in result[0].keys()]
            header = " | ".join(columns)
            separator = "-" * len(header)
            
            rows = [" | ".join(str(val) for val in row.values()) 
                   for row in result[:limit if limit else DEFAULT_QUERY_LIMIT]]
            
            return f"{header}\n{separator}\n" + "\n".join(rows)
    except asyncpg.exceptions.PostgresError as e:
        return f"SQL 执行错误: {str(e)}"
    except Exception as e:
        return f"系统错误: {str(e)}"

# Database helper functions
async def get_all_tables(pool, schema):
    """Get all tables from the database"""
    async with pool.acquire() as conn:
        result = await conn.fetch("""
            SELECT c.relname AS table_name
            FROM pg_class AS c
            JOIN pg_namespace AS n ON n.oid = c.relnamespace
            WHERE NOT EXISTS (
                SELECT 1
                FROM pg_inherits AS i
                WHERE i.inhrelid = c.oid
            )
            AND c.relkind IN ('r', 'p')
            AND n.nspname = $1
            AND c.relname NOT LIKE 'pg_%'
            ORDER BY c.relname;
        """, schema)
        
        return result

async def get_table_schema_info(pool, schema, table_name):
    """Get schema information for a specific table"""
    async with pool.acquire() as conn:
        # 修改：保留了您的查询逻辑，这部分是正确的，用于获取 pg_catalog.col_description
        columns = await conn.fetch("""
            SELECT
                column_name,
                data_type,
                is_nullable,
                column_default,
                character_maximum_length,
                pg_catalog.col_description(
                    format('%I.%I', table_schema, table_name)::regclass::oid, 
                    ordinal_position
                ) as column_comment
            FROM information_schema.columns
            WHERE table_schema = $1
            AND table_name = $2
            ORDER BY ordinal_position;
        """, schema, table_name)
        
        return columns

def format_table_schema(table_name, columns):
    """Format table schema into readable text"""
    if not columns:
        return f"未找到表 '{table_name}'。"
        
    result = [f"表名: {table_name}", "列信息:"]
    for col in columns:
        nullable = "NULL" if col['is_nullable'] == 'YES' else "NOT NULL"
        length = f"({col['character_maximum_length']})" if col['character_maximum_length'] else ""
        default = f" 默认值: {col['column_default']}" if col['column_default'] else ""
        
        # 修改：修复了之前的 bug (定义了但没使用)。
        # 修改：使用强格式 [中文含义: ...] 引导大模型
        comment_str = col['column_comment'] if col['column_comment'] else "无"
        comment = f" --- [中文含义: {comment_str}]"
        
        # 修改：将 comment 拼接到 result 中
        result.append(f"- {col['column_name']} ({col['data_type']}{length}) {nullable}{default}{comment}")
    
    return "\n".join(result)

@mcp.resource("db://tables")
async def list_tables() -> str:
    """列出数据库中的所有表"""
    try:
        async with db_lifespan(mcp) as db_ctx:
            result = await get_all_tables(db_ctx.pool, db_ctx.schema)
            
            if not result:
                return f"在 {db_ctx.schema} 模式下未找到任何表。"

            return "\n".join(row['table_name'] for row in result)
    except asyncpg.exceptions.PostgresError as e:
        return f"SQL 错误: {str(e)}"
    except Exception as e:
        return f"错误: {str(e)}"

@mcp.resource("db://tables/{table_name}")
async def get_table_schema(table_name: str) -> str:
    """获取特定表的架构信息"""
    try:
        schema = os.environ.get("SCHEMA", DEFAULT_SCHEMA)

        async with db_lifespan(mcp) as db_ctx:
            columns = await get_table_schema_info(db_ctx.pool, schema, table_name)
            
            if not columns:
                return f"在 {schema} 模式下未找到表 '{table_name}'。"
            
            return format_table_schema(table_name, columns)
    except asyncpg.exceptions.PostgresError as e:
        return f"SQL 错误: {str(e)}"
    except Exception as e:
        return f"错误: {str(e)}"

@mcp.resource("db://schema")
async def get_all_schemas() -> str:
    """获取数据库中所有表的架构信息"""
    try:
        schema = os.environ.get("SCHEMA", DEFAULT_SCHEMA)
        
        async with db_lifespan(mcp) as db_ctx:
            tables = await get_all_tables(db_ctx.pool, db_ctx.schema)
            
            if not tables:
                return f"在 {db_ctx.schema} 模式下未找到任何表。"
            
            all_schemas = []
            for table in tables:
                table_name = table['table_name']
                columns = await get_table_schema_info(db_ctx.pool, schema, table_name)
                table_schema = format_table_schema(table_name, columns)
                all_schemas.append(table_schema)
                all_schemas.append("") 
            
            return "\n".join(all_schemas)
    except asyncpg.exceptions.PostgresError as e:
        return f"SQL 错误: {str(e)}"
    except Exception as e:
        return f"错误: {str(e)}"

@mcp.prompt()
async def generate_select_query(table_name: str) -> list[PromptMessage]:
    """生成针对特定表的最佳实践 SELECT 查询"""
    try:
        async with db_lifespan(mcp) as db_ctx:
            pool = db_ctx.pool
            async with pool.acquire() as conn:
                columns = await conn.fetch("""
                    SELECT 
                        column_name, 
                        data_type,
                        pg_catalog.col_description(
                            format('%I.%I', table_schema, table_name)::regclass::oid, 
                            ordinal_position
                        ) as column_comment
                    FROM information_schema.columns 
                    WHERE table_schema = $1 AND table_name = $2
                    ORDER BY ordinal_position
                """, db_ctx.schema, table_name)
            
            if not columns:
                return [PromptMessage(f"在模式 '{db_ctx.schema}' 中未找到表 '{table_name}'。")]
            
            # 修改：使用与 format_table_schema 一致的强格式
            columns_text = "\n".join([
                f"- {col['column_name']} ({col['data_type']}) --- [中文含义: {col['column_comment'] or '无'}]" 
                for col in columns
            ])

            # 修改：增加 [Output Instructions] 约束，防止大模型直接输出原始表格
            return [
                PromptMessage(
                    f"""请协助我为 '{table_name}' 表编写一个结构清晰、高效的 SELECT 查询。

表结构信息 (Table Schema):
{columns_text}

重要指令 (Instructions):
1. **字段映射**: 用户提问中的中文概念（如“建设单位项目负责人”）应严格对应表结构中的 [中文含义]。
2. **禁止输出原始数据**: 执行查询后，请阅读结果并总结，**不要**直接打印 Markdown 表格。
3. **最佳实践**:
   - 尽可能使用明确的列名，而不是使用 *
   - 包含 LIMIT 子句以限制结果集大小
   - 考虑添加 WHERE 子句来过滤结果

请基于这些最佳实践，创建一个基本的 SELECT 查询，并用中文解释你的思路："""
                )
            ]
    except Exception as e:
        return [PromptMessage(f"生成查询提示时出错: {str(e)}")]

@mcp.prompt()
async def generate_analytical_query(table_name: str) -> list[PromptMessage]:
    """生成针对特定表的分析性查询"""
    try:
        async with db_lifespan(mcp) as db_ctx:
            pool = db_ctx.pool
            async with pool.acquire() as conn:
                columns = await conn.fetch("""
                    SELECT 
                        column_name, 
                        data_type,
                        pg_catalog.col_description(
                            format('%I.%I', table_schema, table_name)::regclass::oid, 
                            ordinal_position
                        ) as column_comment
                    FROM information_schema.columns 
                    WHERE table_schema = $1 AND table_name = $2
                    ORDER BY ordinal_position
                """, db_ctx.schema, table_name)
            
            if not columns:
                return [PromptMessage(f"在模式 '{db_ctx.schema}' 中未找到表 '{table_name}'。")]
            
            # 修改：此处原代码漏掉了注释，现已加上。使用强格式 [中文含义]
            columns_text = "\n".join([
                f"- {col['column_name']} ({col['data_type']}) --- [中文含义: {col['column_comment'] or '无'}]" 
                for col in columns
            ])
            
            # 修改：增加 [中文含义] 引导
            return [
                PromptMessage(
                    f"""请协助我为 '{table_name}' 表创建一些数据分析查询。

表结构信息 (Table Schema):
{columns_text}

PostgreSQL SQL 最佳实践:
- 适当地使用聚合函数 (COUNT, SUM, AVG, MIN, MAX)
- 使用 GROUP BY 对数据进行有意义的分组聚合
- 需要时使用 HAVING 子句过滤分组
- 考虑使用窗口函数进行高级分析
- 使用正确的缩进和换行格式化 SQL 代码

请为该表创建一组分析查询，并用中文解释每个查询的用途："""
                )
            ]
    except Exception as e:
        return [PromptMessage(f"生成分析查询提示时出错: {str(e)}")]

def main():
    mcp.run(
        transport="sse",
        host="0.0.0.0",
        port=3001,
    )