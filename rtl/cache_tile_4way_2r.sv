module cache_tile_4way_2r #(
    parameter int SETS = 64,
    parameter int TAG_W = 20
) (
    input  logic clk,
    input  logic rst_n,
    input  logic r0_valid,
    input  logic [TAG_W+$clog2(SETS)-1:0] r0_addr,
    output logic r0_hit,
    output logic [63:0] r0_data,
    input  logic r1_valid,
    input  logic [TAG_W+$clog2(SETS)-1:0] r1_addr,
    output logic r1_hit,
    output logic [63:0] r1_data,
    input  logic wr_valid,
    input  logic [TAG_W+$clog2(SETS)-1:0] wr_addr,
    input  logic [63:0] wr_data,
    input  logic [1:0] wr_be,
    input  logic [1:0] wr_way
);
    localparam int SET_W = $clog2(SETS);
    logic [TAG_W-1:0] tags [0:3][0:SETS-1];
    logic valid [0:3][0:SETS-1];
    logic [63:0] data [0:3][0:SETS-1];
    logic [TAG_W-1:0] r0_tag, r1_tag;
    logic [SET_W-1:0] r0_set, r1_set;
    assign r0_tag = r0_addr[TAG_W+SET_W-1:SET_W];
    assign r1_tag = r1_addr[TAG_W+SET_W-1:SET_W];
    assign r0_set = r0_addr[SET_W-1:0];
    assign r1_set = r1_addr[SET_W-1:0];

    always_comb begin
        r0_hit = 1'b0; r0_data = '0;
        r1_hit = 1'b0; r1_data = '0;
        if (r0_valid) begin
            for (int w=0; w<4; w++) if (valid[w][r0_set] && tags[w][r0_set] == r0_tag) begin
                r0_hit = 1'b1; r0_data = data[w][r0_set];
            end
        end
        if (r1_valid) begin
            for (int w=0; w<4; w++) if (valid[w][r1_set] && tags[w][r1_set] == r1_tag) begin
                r1_hit = 1'b1; r1_data = data[w][r1_set];
            end
        end
    end

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            for (int w=0; w<4; w++) for (int s=0; s<SETS; s++) begin
                valid[w][s] <= 1'b0; tags[w][s] <= '0; data[w][s] <= '0;
            end
        end else if (wr_valid) begin
            valid[wr_way][wr_addr[SET_W-1:0]] <= 1'b1;
            tags[wr_way][wr_addr[SET_W-1:0]] <= wr_addr >> SET_W;
            if (wr_be[0]) data[wr_way][wr_addr[SET_W-1:0]][31:0] <= wr_data[31:0];
            if (wr_be[1]) data[wr_way][wr_addr[SET_W-1:0]][63:32] <= wr_data[63:32];
        end
    end
endmodule
