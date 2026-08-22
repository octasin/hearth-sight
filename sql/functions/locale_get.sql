-- locale_get(locale_text, locale) → TEXT；标准访问形态 col ->> 'zhCN'（操作符在下方）
-- locale_text 复合列取语言字段的全仓唯一写法（jsonb ->> 同构：单引号 locale、
-- 未知 locale 返回 NULL）。查询侧禁用点路径 (col)."zhCN"——verify_repo 门禁
-- check_locale_dot_paths 拦截回潮，本文件是唯一白名单（CASE 分支即引号纪律所在）。
-- 约束: 必须 LANGUAGE sql + IMMUTABLE——planner 内联的前提。改 plpgsql 即退化
-- 为逐行真调用，且表达式索引失配（2026-08-23 实测：内联后表达式与
-- (col)."zhCN" 形态的 trgm GIN 索引精确匹配，322 分区全走 Bitmap Index Scan）。
-- 操作符幂等说明: apply_sql_functions 按 locale_get 函数定义 diff 分类；
-- 操作符 DROP+CREATE 仅随函数变化生效，操作符单独被删不自动重建。

CREATE OR REPLACE FUNCTION locale_get(l locale_text, loc text) RETURNS text
LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
  SELECT CASE loc
    WHEN 'enUS' THEN l."enUS" WHEN 'deDE' THEN l."deDE"
    WHEN 'esES' THEN l."esES" WHEN 'esMX' THEN l."esMX"
    WHEN 'frFR' THEN l."frFR" WHEN 'itIT' THEN l."itIT"
    WHEN 'jaJP' THEN l."jaJP" WHEN 'koKR' THEN l."koKR"
    WHEN 'plPL' THEN l."plPL" WHEN 'ptBR' THEN l."ptBR"
    WHEN 'ruRU' THEN l."ruRU" WHEN 'thTH' THEN l."thTH"
    WHEN 'zhCN' THEN l."zhCN" WHEN 'zhTW' THEN l."zhTW"
  END
$$;

DROP OPERATOR IF EXISTS ->>(locale_text, text);
CREATE OPERATOR ->> (
    leftarg = locale_text,
    rightarg = text,
    procedure = locale_get
);
