// One-hot 4:1 post-sense mux.  The AOI22/AOI22/NAND topology avoids a binary
// priority encoder on the read critical path.  Replicate this module per port.
module gf180_cache_way_mux (
    // Packed as way_hit_lane[way*4 + lane], lane = data_bit/16.
    input  logic [15:0]  way_hit_lane,
    input  logic [255:0] way_data,
    output logic [63:0]  data_out
);
    wire [63:0] pair01_n, pair23_n;
    for (genvar b = 0; b < 64; b++) begin : g_bit
        localparam int LANE = b / 16;
        gf180mcu_fd_sc_mcu9t5v0__aoi22_4 u_pair01 (
            .A1(way_data[0*64+b]), .A2(way_hit_lane[0*4+LANE]),
            .B1(way_data[1*64+b]), .B2(way_hit_lane[1*4+LANE]), .ZN(pair01_n[b])
        );
        gf180mcu_fd_sc_mcu9t5v0__aoi22_4 u_pair23 (
            .A1(way_data[2*64+b]), .A2(way_hit_lane[2*4+LANE]),
            .B1(way_data[3*64+b]), .B2(way_hit_lane[3*4+LANE]), .ZN(pair23_n[b])
        );
        gf180mcu_fd_sc_mcu9t5v0__nand2_4 u_merge (
            .A1(pair01_n[b]), .A2(pair23_n[b]), .ZN(data_out[b])
        );
    end
endmodule
