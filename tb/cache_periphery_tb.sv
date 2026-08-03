`timescale 1ns/1ps
module cache_periphery_tb;
    logic e0, e1;
    logic [5:0] a0, a1;
    logic [63:0] wl0, wl1;
    logic [3:0] h0, h1;
    logic [255:0] d0, d1;
    logic hit0, hit1, multi0, multi1;
    logic [63:0] q0, q1;

    cache_local_row_decoder_2r dec (
        .r0_tile_en(e0), .r0_row_addr(a0), .r0_rwl(wl0),
        .r1_tile_en(e1), .r1_row_addr(a1), .r1_rwl(wl1)
    );
    cache_way_mux_2r mux (.*,
        .r0_way_hit(h0), .r0_way_data(d0), .r0_hit(hit0),
        .r0_multi_hit(multi0), .r0_data(q0),
        .r1_way_hit(h1), .r1_way_data(d1), .r1_hit(hit1),
        .r1_multi_hit(multi1), .r1_data(q1)
    );

    initial begin
        e0 = 0; e1 = 0; a0 = 0; a1 = 0; h0 = 0; h1 = 0;
        for (int w = 0; w < 4; w++) begin
            d0[w*64 +: 64] = 64'h1111111111111111 << w;
            d1[w*64 +: 64] = 64'hf00000000000000f ^ w;
        end
        #1;
        for (int r = 0; r < 64; r++) begin
            e0 = 1; a0 = r[5:0];
            e1 = 1; a1 = (63-r);
            #1;
            if (wl0 !== (64'b1 << r)) $fatal(1, "port0 row decode failed: %0d", r);
            if (wl1 !== (64'b1 << (63-r))) $fatal(1, "port1 row decode failed: %0d", 63-r);
        end
        e0 = 0; e1 = 0; #1;
        if (wl0 != 0 || wl1 != 0) $fatal(1, "disabled decoder is not zero");

        for (int w = 0; w < 4; w++) begin
            h0 = 4'b0001 << w;
            h1 = 4'b1000 >> w;
            #1;
            if (!hit0 || multi0 || q0 !== d0[w*64 +: 64]) $fatal(1, "port0 way mux failed: %0d", w);
            if (!hit1 || multi1 || q1 !== d1[(3-w)*64 +: 64]) $fatal(1, "port1 way mux failed: %0d", 3-w);
        end
        h0 = 4'b0011; #1;
        if (!multi0) $fatal(1, "multi-hit detector failed");
        $display("PASS: dual decoder and dual way mux exhaustive checks");
        $finish;
    end
endmodule
