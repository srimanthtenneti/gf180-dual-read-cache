// Low-latency 14-bit dual-rail tag match for ADDR_W=40.  The tag RAM stores
// both polarities; this costs little beside the data array and removes a slow
// XNOR from the critical path.  Four output lanes limit hit fanout to 16 mux
// bits per lane.
module gf180_cache_tag_match14 (
    input  logic [13:0] query_tag,
    input  logic [13:0] query_tag_b,
    input  logic [13:0] stored_tag,
    input  logic [13:0] stored_tag_b,
    input  logic        valid_n,
    output logic [3:0]  hit_lane
);
    wire [13:0] mismatch;
    wire [3:0] group_mismatch;
    wire tie_lo, hit_unbuf, hit_prebuf;

    gf180mcu_fd_sc_mcu9t5v0__tiel u_tie_lo(.ZN(tie_lo));
    for (genvar b = 0; b < 14; b++) begin : g_compare
        // mismatch = !((query & stored) | (query_b & stored_b)).
        gf180mcu_fd_sc_mcu9t5v0__aoi22_4 u_compare (
            .A1(query_tag[b]), .A2(stored_tag[b]),
            .B1(query_tag_b[b]), .B2(stored_tag_b[b]), .ZN(mismatch[b])
        );
    end
    gf180mcu_fd_sc_mcu9t5v0__or4_4 u_group0 (
        .A1(mismatch[0]), .A2(mismatch[1]),
        .A3(mismatch[2]), .A4(mismatch[3]), .Z(group_mismatch[0])
    );
    gf180mcu_fd_sc_mcu9t5v0__or4_4 u_group1 (
        .A1(mismatch[4]), .A2(mismatch[5]),
        .A3(mismatch[6]), .A4(mismatch[7]), .Z(group_mismatch[1])
    );
    gf180mcu_fd_sc_mcu9t5v0__or4_4 u_group2 (
        .A1(mismatch[8]), .A2(mismatch[9]),
        .A3(mismatch[10]), .A4(mismatch[11]), .Z(group_mismatch[2])
    );
    gf180mcu_fd_sc_mcu9t5v0__or4_4 u_group3 (
        .A1(mismatch[12]), .A2(mismatch[13]),
        .A3(valid_n), .A4(tie_lo), .Z(group_mismatch[3])
    );
    gf180mcu_fd_sc_mcu9t5v0__nor4_4 u_final (
        .A1(group_mismatch[0]), .A2(group_mismatch[1]),
        .A3(group_mismatch[2]), .A4(group_mismatch[3]), .ZN(hit_unbuf)
    );
    gf180mcu_fd_sc_mcu9t5v0__buf_4 u_hit_prebuf(.I(hit_unbuf), .Z(hit_prebuf));
    for (genvar lane = 0; lane < 4; lane++) begin : g_hit_lane
        gf180mcu_fd_sc_mcu9t5v0__buf_12 u_hit_buf(
            .I(hit_prebuf), .Z(hit_lane[lane])
        );
    end
endmodule

