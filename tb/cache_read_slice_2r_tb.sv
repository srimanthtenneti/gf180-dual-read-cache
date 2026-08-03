`timescale 1ns/1ps
module cache_read_slice_2r_tb;
    logic r0_req, r1_req, r0_tile_selected, r1_tile_selected;
    logic [39:0] r0_addr, r1_addr;
    logic [255:0] r0_sensed_way_data, r1_sensed_way_data;
    logic [55:0] r0_stored_way_tags, r1_stored_way_tags;
    logic [3:0] r0_way_valid, r1_way_valid;
    logic [63:0] r0_rwl, r1_rwl, r0_data, r1_data;
    logic r0_hit, r1_hit, r0_multi_hit, r1_multi_hit;

    cache_read_slice_2r dut(.*);

    function automatic [39:0] mkaddr(input [13:0] tag, input [20:0] set,
                                      input [1:0] beat, input [2:0] byte_off);
        mkaddr = {tag, set, beat, byte_off};
    endfunction

    initial begin
        r0_req=0; r1_req=0; r0_tile_selected=0; r1_tile_selected=0;
        r0_addr=0; r1_addr=0; r0_sensed_way_data=0; r1_sensed_way_data=0;
        r0_stored_way_tags=0; r1_stored_way_tags=0;
        r0_way_valid=0; r1_way_valid=0;
        r0_sensed_way_data[2*64 +: 64] = 64'h0123_4567_89ab_cdef;
        r1_sensed_way_data[1*64 +: 64] = 64'hfeed_face_cafe_f00d;
        r0_stored_way_tags[2*14 +: 14] = 14'h1555;
        r1_stored_way_tags[1*14 +: 14] = 14'h2aaa;
        r0_way_valid[2]=1; r1_way_valid[1]=1;
        // row is set[5:0]; choose independent rows 37 and 11.
        r0_addr=mkaddr(14'h1555, 21'h123425, 2'd2, 3'd0);
        r1_addr=mkaddr(14'h2aaa, 21'h0abc0b, 2'd1, 3'd0);
        r0_req=1; r1_req=1; r0_tile_selected=1; r1_tile_selected=1; #1;
        if (!r0_hit || r0_data !== 64'h0123_4567_89ab_cdef)
            $fatal(1,"port0 integrated read failed");
        if (!r1_hit || r1_data !== 64'hfeed_face_cafe_f00d)
            $fatal(1,"port1 integrated read failed");
        if (r0_rwl !== (64'b1 << 6'h25) || r1_rwl !== (64'b1 << 6'h0b))
            $fatal(1,"integrated row selection failed");
        r0_stored_way_tags[3*14 +: 14]=14'h1555; r0_way_valid[3]=1; #1;
        if (!r0_multi_hit) $fatal(1,"integrated multi-hit detection failed");
        $display("PASS: two-port read slice integration");
        $finish;
    end
endmodule

