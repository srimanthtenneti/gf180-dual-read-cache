// Functional integration shell for one four-way, 64-row, 64-bit beat slice.
// Analog precharge/sense phases are external; sensed data and tag-array data
// enter this shell after their respective local read circuits.
module cache_read_slice_2r #(
    parameter int ADDR_W = 40
) (
    input  logic              r0_req,
    input  logic [ADDR_W-1:0] r0_addr,
    input  logic              r0_tile_selected,
    input  logic [255:0]      r0_sensed_way_data,
    input  logic [55:0]       r0_stored_way_tags,
    input  logic [3:0]        r0_way_valid,
    output logic [63:0]       r0_rwl,
    output logic              r0_hit,
    output logic              r0_multi_hit,
    output logic [63:0]       r0_data,

    input  logic              r1_req,
    input  logic [ADDR_W-1:0] r1_addr,
    input  logic              r1_tile_selected,
    input  logic [255:0]      r1_sensed_way_data,
    input  logic [55:0]       r1_stored_way_tags,
    input  logic [3:0]        r1_way_valid,
    output logic [63:0]       r1_rwl,
    output logic              r1_hit,
    output logic              r1_multi_hit,
    output logic [63:0]       r1_data
);
    logic [13:0] r0_tag, r1_tag;
    logic [9:0] unused_bank0, unused_bank1;
    logic [2:0] unused_group0, unused_group1, unused_byte0, unused_byte1;
    logic [1:0] unused_mat0, unused_mat1, unused_beat0, unused_beat1;
    logic [5:0] r0_row, r1_row;
    logic [3:0] r0_way_hit, r1_way_hit;

    cache_address_partition #(.ADDR_W(ADDR_W)) u_addr0 (
        .byte_addr(r0_addr), .tag(r0_tag), .bank(unused_bank0),
        .group(unused_group0), .mat(unused_mat0), .row(r0_row),
        .beat(unused_beat0), .byte_offset(unused_byte0)
    );
    cache_address_partition #(.ADDR_W(ADDR_W)) u_addr1 (
        .byte_addr(r1_addr), .tag(r1_tag), .bank(unused_bank1),
        .group(unused_group1), .mat(unused_mat1), .row(r1_row),
        .beat(unused_beat1), .byte_offset(unused_byte1)
    );

    cache_local_row_decoder_2r u_decode (
        .r0_tile_en(r0_req & r0_tile_selected), .r0_row_addr(r0_row), .r0_rwl(r0_rwl),
        .r1_tile_en(r1_req & r1_tile_selected), .r1_row_addr(r1_row), .r1_rwl(r1_rwl)
    );

    always_comb begin
        for (int w = 0; w < 4; w++) begin
            r0_way_hit[w] = r0_req & r0_way_valid[w] &
                            (r0_stored_way_tags[w*14 +: 14] == r0_tag);
            r1_way_hit[w] = r1_req & r1_way_valid[w] &
                            (r1_stored_way_tags[w*14 +: 14] == r1_tag);
        end
    end

    cache_way_mux_2r u_way_mux (
        .r0_way_hit(r0_way_hit), .r0_way_data(r0_sensed_way_data),
        .r0_hit(r0_hit), .r0_multi_hit(r0_multi_hit), .r0_data(r0_data),
        .r1_way_hit(r1_way_hit), .r1_way_data(r1_sensed_way_data),
        .r1_hit(r1_hit), .r1_multi_hit(r1_multi_hit), .r1_data(r1_data)
    );
endmodule

