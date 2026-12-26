import java.util.*;
import rescuecore2.messages.Command;
import rescuecore2.standard.components.StandardAgent;
import rescuecore2.standard.entities.*;
import rescuecore2.worldmodel.ChangeSet;

public final class Idle extends StandardAgent<StandardEntity> {
    protected EnumSet<StandardEntityURN> getRequestedEntityURNsEnum() {
        return EnumSet.of(StandardEntityURN.AMBULANCE_TEAM, StandardEntityURN.FIRE_BRIGADE,
            StandardEntityURN.POLICE_FORCE, StandardEntityURN.FIRE_STATION,
            StandardEntityURN.POLICE_OFFICE, StandardEntityURN.AMBULANCE_CENTRE);
    }
    protected void think(int t, ChangeSet changed, Collection<Command> heard) {sendRest(t);}
}
