from pox.core import core
import pox.openflow.libopenflow_01 as of
from pox.lib.addresses import EthAddr
from pox.lib.packet import ethernet, ipv4

log = core.getLogger()

class Firewall(object):

    def __init__(self, connection):
        self.connection = connection
        connection.addListeners(self)

    def _handle_ConnectionUp(self, event):
        log.info("Switch connected!")

        # =========================
        #  RULE 1: Block IP
        # =========================
        msg1 = of.ofp_flow_mod()
        msg1.priority = 100
        msg1.match.dl_type = 0x0800  # IP
        msg1.match.nw_src = "10.0.0.1"
        msg1.actions = []  # DROP
        event.connection.send(msg1)

        log.info("Blocking IP: 10.0.0.1")

        # =========================
        #  RULE 2: Block MAC
        # =========================
        msg2 = of.ofp_flow_mod()
        msg2.priority = 100
        msg2.match.dl_src = EthAddr("00:00:00:00:00:01")
        msg2.actions = []  # DROP
        event.connection.send(msg2)

        log.info("Blocking MAC: 00:00:00:00:00:01")

        # =========================
        #  RULE 3: Block HTTP (Port 80)
        # =========================
        msg3 = of.ofp_flow_mod()
        msg3.priority = 100
        msg3.match.dl_type = 0x0800
        msg3.match.nw_proto = 6  # TCP
        msg3.match.tp_dst = 80
        msg3.actions = []  # DROP
        event.connection.send(msg3)

        log.info("Blocking TCP Port 80 (HTTP)")

        # =========================
        #  RULE 4: Allow others
        # =========================
        msg4 = of.ofp_flow_mod()
        msg4.priority = 0
        msg4.actions.append(of.ofp_action_output(port=of.OFPP_FLOOD))
        event.connection.send(msg4)

        log.info("Allowing remaining traffic")

    # =========================
    #  PACKET IN HANDLER
    # =========================
    def _handle_PacketIn(self, event):
        packet = event.parsed

        if not packet.parsed:
            log.warning("Ignoring incomplete packet")
            return

        log.info("Packet received")

        # Extract Ethernet
        eth = packet

        # Extract IP if exists
        ip = packet.find('ipv4')

        if ip:
            log.info("IP Packet: %s -> %s", ip.srcip, ip.dstip)

        # Default: flood packet
        msg = of.ofp_packet_out()
        msg.data = event.ofp
        msg.actions.append(of.ofp_action_output(port=of.OFPP_FLOOD))
        msg.in_port = event.port

        event.connection.send(msg)


def launch():
    def start_switch(event):
        log.info("Controlling %s" % (event.connection,))
        Firewall(event.connection)

    core.openflow.addListenerByName("ConnectionUp", start_switch)
