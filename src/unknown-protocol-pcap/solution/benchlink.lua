-- BenchLink dissector for Wireshark (reference solution).
--
-- Load it for one session:
--   wireshark -X lua_script:benchlink.lua ../capture.pcap
--   tshark    -X lua_script:benchlink.lua -r ../capture.pcap -V
-- or copy it into Wireshark's personal Lua plugins folder
-- (Help -> About Wireshark -> Folders) to load it every time.
--
-- Uses dissect_tcp_pdus so frames that share a TCP segment, or span two,
-- are split on the length field.

local benchlink = Proto("benchlink", "BenchLink sensor protocol")

local msg_types = {
    [0x01] = "HELLO", [0x02] = "WELCOME", [0x10] = "READING", [0x20] = "CONFIG",
    [0x7D] = "NAK", [0x7E] = "BYE", [0x7F] = "ACK",
}

local f = {
    magic    = ProtoField.string("benchlink.magic", "Magic"),
    version  = ProtoField.uint8("benchlink.version", "Version"),
    msg_type = ProtoField.uint8("benchlink.type", "Message type", base.HEX, msg_types),
    seq      = ProtoField.uint16("benchlink.seq", "Sequence"),
    length   = ProtoField.uint16("benchlink.length", "Payload length"),
    checksum = ProtoField.uint8("benchlink.checksum", "Checksum", base.HEX),
    cs_ok    = ProtoField.bool("benchlink.checksum_ok", "Checksum OK"),
    device   = ProtoField.string("benchlink.device", "Device id"),
    fw       = ProtoField.string("benchlink.firmware", "Firmware"),
    session  = ProtoField.uint32("benchlink.session", "Session id", base.HEX),
    interval = ProtoField.uint16("benchlink.interval", "Interval (s)"),
    sensor   = ProtoField.uint8("benchlink.sensor", "Sensor id"),
    temp     = ProtoField.int16("benchlink.temp_raw", "Temperature (0.01 C)"),
    humidity = ProtoField.uint16("benchlink.humidity_raw", "Humidity (0.01 %)"),
    battery  = ProtoField.uint16("benchlink.battery_mv", "Battery (mV)"),
    acked    = ProtoField.uint16("benchlink.acked_seq", "Acknowledged sequence"),
}
benchlink.fields = f

local ef_bad_cs = ProtoExpert.new("benchlink.bad_checksum", "Bad BenchLink checksum",
                                  expert.group.CHECKSUM, expert.severity.WARN)
benchlink.experts = { ef_bad_cs }

local HEADER_LEN = 8

local function frame_len(tvb, pinfo, offset)
    return HEADER_LEN + tvb(offset + 6, 2):uint() + 1
end

local function dissect_frame(tvb, pinfo, tree)
    local mtype = tvb(3, 1):uint()
    local plen = tvb(6, 2):uint()
    local name = msg_types[mtype] or string.format("0x%02X", mtype)

    local t = tree:add(benchlink, tvb(), "BenchLink " .. name)
    t:add(f.magic, tvb(0, 2))
    t:add(f.version, tvb(2, 1))
    t:add(f.msg_type, tvb(3, 1))
    t:add(f.seq, tvb(4, 2))
    t:add(f.length, tvb(6, 2))

    local p = tvb(HEADER_LEN, plen)
    local info = name .. " seq=" .. tvb(4, 2):uint()
    if mtype == 0x01 then
        local n = p(0, 1):uint()
        t:add(f.device, p(1, n))
        t:add(f.fw, p(1 + n, 2), p(1 + n, 1):uint() .. "." .. p(2 + n, 1):uint())
        info = info .. " " .. p(1, n):string()
    elseif mtype == 0x02 then
        t:add(f.session, p(0, 4))
    elseif mtype == 0x20 then
        t:add(f.interval, p(0, 2))
        info = info .. " interval=" .. p(0, 2):uint() .. "s"
    elseif mtype == 0x10 then
        t:add(f.sensor, p(0, 1))
        local temp = p(1, 2):int()
        t:add(f.temp, p(1, 2)):append_text(string.format(" (%.2f C)", temp / 100))
        t:add(f.humidity, p(3, 2)):append_text(string.format(" (%.2f %%)", p(3, 2):uint() / 100))
        t:add(f.battery, p(5, 2))
        info = info .. string.format(" sensor=%d %.2fC", p(0, 1):uint(), temp / 100)
    elseif mtype == 0x7D or mtype == 0x7F then
        t:add(f.acked, p(0, 2))
        info = info .. " for=" .. p(0, 2):uint()
    end

    local sum = 0
    for i = 0, HEADER_LEN + plen - 1 do sum = sum + tvb(i, 1):uint() end
    local cs_item = t:add(f.checksum, tvb(HEADER_LEN + plen, 1))
    local ok = (sum % 256) == tvb(HEADER_LEN + plen, 1):uint()
    t:add(f.cs_ok, ok):set_generated()
    if not ok then
        cs_item:add_proto_expert_info(ef_bad_cs)
        info = info .. " [BAD CHECKSUM]"
    end

    pinfo.cols.protocol = "BenchLink"
    local cur = tostring(pinfo.cols.info)
    if cur:find("BenchLink:", 1, true) then
        pinfo.cols.info:append(" | " .. info)
    else
        pinfo.cols.info = "BenchLink: " .. info
    end
    return tvb:len()
end

function benchlink.dissector(tvb, pinfo, tree)
    dissect_tcp_pdus(tvb, tree, HEADER_LEN, frame_len, dissect_frame)
    return tvb:len()
end

DissectorTable.get("tcp.port"):add(50555, benchlink)
