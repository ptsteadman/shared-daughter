import kernel.*;
import java.util.*;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import rescuecore2.messages.Command;
import rescuecore2.config.Config;
import rescuecore2.worldmodel.EntityID;
import rescuecore2.standard.entities.*;
import rescuecore2.standard.kernel.comms.RadioChannel;
import rescuecore2.standard.messages.*;

/** Use the server's radio channel with a lockstep Kimi round and mute the sample team's speech. */
public class DecisionClock extends TimedCommandCollector {
    private RadioChannel radio;
    public void initialise(Config config) {
        super.initialise(config);
        radio = new RadioChannel(config,1);
    }
    static void await(Path path) throws Exception {
        for(int i=0;i<2000;i++){
            if(Files.exists(path))return;
            Thread.sleep(50);
        }
        throw new Exception("Decision timed out");
    }
    public Collection<Command> getAgentCommands(Collection<AgentProxy> agents, int t) throws InterruptedException {
        Set<EntityID> civilians=new HashSet<>();
        List<AmbulanceTeam> units=new ArrayList<>();
        for(AgentProxy a:agents){
            if(a.getControlledEntity() instanceof Civilian c)civilians.add(c.getID());
            if(a.getControlledEntity() instanceof AmbulanceTeam u)units.add(u);
        }
        units.sort(Comparator.comparingInt(u->u.getID().getValue()));
        if(t==5 || t==60 || t==115 || t==160){
            Path root=Path.of(System.getProperty("log4j.log.dir"));
            try {
                Files.writeString(root.resolve("pause"+t),"");
                await(root.resolve("send"+t));
                radio.timestep();
                for(AmbulanceTeam u:units)radio.addSubscriber(u);
                for(AmbulanceTeam u:units){
                    byte[] data=Files.readAllBytes(root.resolve(t+"-"+u.getID().getValue()+".packet"));
                    if(data.length>5)throw new Exception("Oversize");
                    if(data.length>0)radio.push(new AKSpeak(u.getID(),t,1,data));
                }
                for(AmbulanceTeam u:units){
                    StringBuilder s=new StringBuilder();
                    for(AKSpeak p:radio.getMessagesForAgent(u))if(!p.getAgentID().equals(u.getID()))
                        s.append(p.getAgentID().getValue()).append(" ").append(new String(p.getContent(),StandardCharsets.US_ASCII)).append("\n");
                    Files.writeString(root.resolve(t+"-"+u.getID().getValue()+".heard"),s);
                }
                Files.writeString(root.resolve("heard"+t),"");
                await(root.resolve("resume"+t));
            } catch (Exception ex) {throw new RuntimeException(ex);}
        }
        Collection<Command> actions=super.getAgentCommands(agents,t);
        actions.removeIf(c->!civilians.contains(c.getAgentID()) && (c instanceof AKSpeak || c instanceof AKSubscribe || c instanceof AKSay || c instanceof AKTell));
        return actions;
    }
}
