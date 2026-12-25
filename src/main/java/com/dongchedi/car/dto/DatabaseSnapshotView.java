package com.dongchedi.car.dto;

import java.util.List;

/**
 * 管理端数据库只读快照。
 */
public record DatabaseSnapshotView(
        String databaseType,
        int tableCount,
        long totalRows,
        int limit,
        List<DatabaseTableView> tables) {
}
