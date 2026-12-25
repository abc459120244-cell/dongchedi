package com.dongchedi.car.dto;

import java.util.List;
import java.util.Map;

/**
 * 管理端只读数据库表格视图。
 */
public record DatabaseTableView(
        String name,
        String label,
        String description,
        long count,
        List<String> columns,
        List<Map<String, Object>> rows) {
}
