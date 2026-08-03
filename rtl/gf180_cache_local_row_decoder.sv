// GF180 9-track 5 V-tolerant standard-cell implementation, characterized at
// the library's 3.3 V operating points.  One instance is required per read
// port; do not share predecode nodes between the two physical read ports.
module gf180_cache_local_row_decoder (
    input  logic       tile_en,
    input  logic [5:0] row_addr,
    output logic [63:0] rwl
);
    wire [5:0] row_addr_n;
    wire [3:0] pre_n [0:2];
    wire [3:0] pre_n_branch [0:2][0:3];
    wire tile_disable;
    wire [63:0] decoded;
    wire [63:0] rwl_prebuf;

    for (genvar b = 0; b < 6; b++) begin : g_addr_inv
        gf180mcu_fd_sc_mcu9t5v0__inv_4 u_inv (
            .I(row_addr[b]), .ZN(row_addr_n[b])
        );
    end
    gf180mcu_fd_sc_mcu9t5v0__inv_4 u_tile_inv (
        .I(tile_en), .ZN(tile_disable)
    );

    for (genvar g = 0; g < 3; g++) begin : g_predecode
        gf180mcu_fd_sc_mcu9t5v0__nand2_4 u_pre0 (
            .A1(row_addr_n[2*g]), .A2(row_addr_n[2*g+1]), .ZN(pre_n[g][0])
        );
        gf180mcu_fd_sc_mcu9t5v0__nand2_4 u_pre1 (
            .A1(row_addr[2*g]), .A2(row_addr_n[2*g+1]), .ZN(pre_n[g][1])
        );
        gf180mcu_fd_sc_mcu9t5v0__nand2_4 u_pre2 (
            .A1(row_addr_n[2*g]), .A2(row_addr[2*g+1]), .ZN(pre_n[g][2])
        );
        gf180mcu_fd_sc_mcu9t5v0__nand2_4 u_pre3 (
            .A1(row_addr[2*g]), .A2(row_addr[2*g+1]), .ZN(pre_n[g][3])
        );
        // Each predecode output originally drove 16 final NOR inputs.  Four
        // local replicas reduce that electrical fanout to four per branch.
        for (genvar sel = 0; sel < 4; sel++) begin : g_sel
            for (genvar branch = 0; branch < 4; branch++) begin : g_branch
                gf180mcu_fd_sc_mcu9t5v0__buf_4 u_branch (
                    .I(pre_n[g][sel]), .Z(pre_n_branch[g][sel][branch])
                );
            end
        end
    end

    for (genvar r = 0; r < 64; r++) begin : g_final_decode
        localparam int P0 = (r >> 0) & 3;
        localparam int P1 = (r >> 2) & 3;
        localparam int P2 = (r >> 4) & 3;
        localparam int B01 = (r >> 4) & 3;
        localparam int B2 = (r >> 2) & 3;
        gf180mcu_fd_sc_mcu9t5v0__nor4_4 u_final (
            .A1(pre_n_branch[0][P0][B01]),
            .A2(pre_n_branch[1][P1][B01]),
            .A3(pre_n_branch[2][P2][B2]),
            .A4(tile_disable), .ZN(decoded[r])
        );
        // Two-stage taper isolates the high-fanout final decoder from the
        // 448 um local RWL and the gates of 64 read-access transistors.
        gf180mcu_fd_sc_mcu9t5v0__buf_4 u_prebuf (
            .I(decoded[r]), .Z(rwl_prebuf[r])
        );
        gf180mcu_fd_sc_mcu9t5v0__buf_12 u_rwlbuf (
            .I(rwl_prebuf[r]), .Z(rwl[r])
        );
    end
endmodule
