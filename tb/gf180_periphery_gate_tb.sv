`timescale 1ns/1ps
module gf180_periphery_gate_tb;
    logic en;
    logic [5:0] addr;
    wire [63:0] rwl;
    logic [3:0] hit;
    logic [15:0] hit_lane_bus;
    logic [255:0] way_data;
    wire [63:0] q;
    logic d, we;
    wire bl, br;
    logic [13:0] query_tag, stored_tag;
    logic valid_n;
    wire [3:0] tag_hit_lane;

    gf180_cache_local_row_decoder dec(.tile_en(en), .row_addr(addr), .rwl(rwl));
    gf180_cache_way_mux mux(
        .way_hit_lane(hit_lane_bus), .way_data(way_data), .data_out(q)
    );
    gf180_cache_write_driver wr(.data_in(d), .write_en(we), .bl(bl), .br(br));
    gf180_cache_tag_match14 tag_cmp(
        .query_tag(query_tag), .query_tag_b(~query_tag),
        .stored_tag(stored_tag), .stored_tag_b(~stored_tag),
        .valid_n(valid_n), .hit_lane(tag_hit_lane)
    );

    initial begin
        en = 0; addr = 0; hit = 0; hit_lane_bus = 0; way_data = 0; d = 0; we = 0;
        query_tag = 14'h2a55; stored_tag = 14'h2a55; valid_n = 1; #1;
        for (int r = 0; r < 64; r++) begin
            en = 1; addr = r[5:0]; #1;
            if (rwl !== (64'b1 << r)) $fatal(1, "gate decoder failed row %0d", r);
        end
        en = 0; #1;
        if (rwl !== 0) $fatal(1, "gate decoder enable failed");

        way_data[0*64 +: 64] = 64'h0123456789abcdef;
        way_data[1*64 +: 64] = 64'h1111222233334444;
        way_data[2*64 +: 64] = 64'h5555666677778888;
        way_data[3*64 +: 64] = 64'hdeadbeefcafef00d;
        for (int w = 0; w < 4; w++) begin
            hit = 4'b0001 << w;
            for (int lane = 0; lane < 4; lane++)
                hit_lane_bus[w*4 + lane] = 1'b1;
            #1;
            if (q !== way_data[w*64 +: 64]) $fatal(1, "gate way mux failed way %0d", w);
            hit_lane_bus = '0;
        end

        we = 0; #1;
        if (bl !== 1'bz || br !== 1'bz) $fatal(1, "write driver not tristated");
        we = 1; d = 0; #1;
        if (bl !== 0 || br !== 1) $fatal(1, "write driver data=0 failed");
        d = 1; #1;
        if (bl !== 1 || br !== 0) $fatal(1, "write driver data=1 failed");
        if (tag_hit_lane !== 0) $fatal(1, "invalid tag reported a hit");
        valid_n = 0; #1;
        if (tag_hit_lane !== 4'b1111) $fatal(1, "equal valid tag missed");
        for (int b = 0; b < 14; b++) begin
            stored_tag = query_tag ^ (14'b1 << b); #1;
            if (tag_hit_lane !== 0) $fatal(1, "tag mismatch bit %0d reported a hit", b);
        end
        $display("PASS: GF180 decoder, tag compare, way mux, and write driver");
        $finish;
    end
endmodule
