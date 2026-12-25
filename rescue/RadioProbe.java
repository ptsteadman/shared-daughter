import java.util.Collection;
import java.util.EnumSet;
import rescuecore2.messages.Command;
import rescuecore2.standard.components.StandardAgent;
import rescuecore2.standard.entities.Human;
import rescuecore2.standard.entities.StandardEntityURN;
import rescuecore2.standard.messages.AKSpeak;
import rescuecore2.worldmodel.ChangeSet;

/** Transport control only. No rescue decisions and no model calls. */
public final class RadioProbe extends StandardAgent<Human> {
    @Override
    protected EnumSet<StandardEntityURN> getRequestedEntityURNsEnum() {
        return EnumSet.of(StandardEntityURN.AMBULANCE_TEAM,
            StandardEntityURN.FIRE_BRIGADE, StandardEntityURN.POLICE_FORCE);
    }

    @Override
    protected void think(int t, ChangeSet changes, Collection<Command> heard) {
        int received = 0, empty = 0, self = 0;
        for (Command c : heard) {
            if (c instanceof AKSpeak s && s.getChannel() == 1) {
                if (s.getAgentID().equals(getID())) self++;
                else if (s.getContent().length == 0) empty++;
                else if (s.getContent().length == 32 && s.getContent()[0] == t-1) received++;
            }
        }
        System.out.printf("PROBE %d %d %d %d %d%n", t, getID().getValue(), received, empty, self);
        if (t <= 4) sendSubscribe(t, 1);
        else {
            byte[] packet = new byte[32];
            packet[0] = (byte)t;
            sendSpeak(t, 1, packet);
        }
        sendRest(t);
    }
}
