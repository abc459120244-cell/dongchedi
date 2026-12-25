package com.dongchedi.car.service;

import java.sql.Connection;
import java.sql.SQLException;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import com.dongchedi.car.dto.DatabaseSnapshotView;
import com.dongchedi.car.dto.DatabaseTableView;

/**
 * 管理员只读查看数据库表和数据。
 *
 * <p>所有表和字段均来自固定白名单，不接受前端传入 SQL。用户密码哈希等敏感字段不会返回。
 */
@Service
public class DatabaseInspectorService {

    private static final int DEFAULT_LIMIT = 20;
    private static final int MAX_LIMIT = 100;

    private static final List<TableDefinition> TABLES = List.of(
            new TableDefinition("car", "车型与车源", "买家浏览、筛选和推荐的车型，以及商家车源信息。",
                    List.of("id", "name", "brand", "level", "body_type", "energy_type", "price", "seats",
                            "max_power_kw", "zero_to_hundred_seconds", "monthly_sales", "user_score",
                            "status", "dealer_id", "photo_url", "created_at", "updated_at")),
            new TableDefinition("user_account", "用户账号", "买家、商家和管理员账号；只显示是否启用，不返回密码哈希。",
                    List.of("id", "username", "nickname", "role", "enabled", "created_at")),
            new TableDefinition("favorite", "用户收藏", "用户与车型的收藏关系。",
                    List.of("id", "user_id", "car_id", "created_at")),
            new TableDefinition("car_order", "预约与询价订单", "买家提交的预约试驾、询价和意向订单。",
                    List.of("id", "car_id", "car_name", "dealer_id", "buyer_id", "buyer_name", "contact_name",
                            "contact_phone", "type", "status", "dealer_reply", "created_at", "updated_at")),
            new TableDefinition("notification", "站内消息", "订单变化与系统通知，也用于 SSE 离线补偿。",
                    List.of("id", "user_id", "type", "title", "content", "ref_id", "read_flag", "created_at")),
            new TableDefinition("review", "车主评价", "用户对车型的评分与文字评价。",
                    List.of("id", "car_id", "user_id", "user_name", "rating", "content", "created_at", "updated_at")),
            new TableDefinition("operation_log", "操作审计日志", "车源、订单、图片和账号管理操作记录。",
                    List.of("id", "operator_id", "operator_name", "operator_role", "action", "target_type",
                            "target_id", "detail", "created_at")));

    private final JdbcTemplate jdbcTemplate;

    public DatabaseInspectorService(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    public DatabaseSnapshotView inspect(int requestedLimit) {
        int limit = requestedLimit <= 0 ? DEFAULT_LIMIT : Math.min(requestedLimit, MAX_LIMIT);
        List<DatabaseTableView> tables = TABLES.stream().map(table -> load(table, limit)).toList();
        long totalRows = tables.stream().mapToLong(DatabaseTableView::count).sum();
        return new DatabaseSnapshotView(databaseType(), tables.size(), totalRows, limit, tables);
    }

    private DatabaseTableView load(TableDefinition definition, int limit) {
        Long count = jdbcTemplate.queryForObject(
                "SELECT COUNT(*) FROM " + definition.name(), Long.class);
        String sql = "SELECT " + String.join(", ", definition.columns())
                + " FROM " + definition.name() + " ORDER BY id DESC LIMIT " + limit;
        List<Map<String, Object>> rows = jdbcTemplate.queryForList(sql).stream()
                .map(row -> normalizeRow(row, definition.columns()))
                .toList();
        return new DatabaseTableView(
                definition.name(), definition.label(), definition.description(),
                count == null ? 0 : count, definition.columns(), rows);
    }

    private Map<String, Object> normalizeRow(Map<String, Object> raw, List<String> columns) {
        Map<String, Object> result = new LinkedHashMap<>();
        Map<String, Object> byLowerCaseName = new LinkedHashMap<>();
        raw.forEach((key, value) -> byLowerCaseName.put(key.toLowerCase(Locale.ROOT), value));
        for (String column : columns) {
            result.put(column, byLowerCaseName.get(column.toLowerCase(Locale.ROOT)));
        }
        return result;
    }

    private String databaseType() {
        try (Connection connection = jdbcTemplate.getDataSource().getConnection()) {
            return connection.getMetaData().getDatabaseProductName();
        } catch (SQLException | RuntimeException ex) {
            return "Unknown";
        }
    }

    private record TableDefinition(String name, String label, String description, List<String> columns) {
    }
}
