import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import json
from typing import Tuple, List, Dict

# Baccarat probabilities
BANKER_WIN_PROB = 0.4586
PLAYER_WIN_PROB = 0.4462
TIE_PROB = 0.0952

# Strategy parameters
STARTING_BANKROLL = 1000.00
STARTING_BET = 2.00
SWITCH_BET_THRESHOLD = 0.20
BANKER_COMMISSION = 0.05

# Player increment is always $0.20
PLAYER_INCREMENT = 0.20

# Banker increment pattern: (bet_threshold, increment_at_that_level)
# The increment changes when bet reaches certain thresholds
BANKER_INCREMENT_TABLE = [
    (1.00, 0.20),
    (2.00, 0.30),
    (4.00, 0.40),
    (6.00, 0.50),
    (9.00, 0.70),
    (13.50, 1.00),
    (20.00, 1.50),
    (30.00, 2.30),
    (45.00, 3.4),
    (68.00, 5.13),
    (102.54, 7.70),
    (153.81, 11.54),
    (230.72, 17.31),
    (346.08, 25.97),
    (519.12, 38.95),
    (778.68, 58.43),
    (1168.02, 87.64),
]


def get_banker_increment(current_bet: float) -> float:
    """
    Get the appropriate increment for Banker bets based on current bet size.
    Uses the increment table pattern where increment scales by ~1.5x.
    """
    for i in range(len(BANKER_INCREMENT_TABLE) - 1, -1, -1):
        if current_bet >= BANKER_INCREMENT_TABLE[i][0]:
            return BANKER_INCREMENT_TABLE[i][1]
    return BANKER_INCREMENT_TABLE[0][1]


class BaccaratStrategy:
    def __init__(self, starting_bankroll: float = STARTING_BANKROLL):
        self.initial_bankroll = starting_bankroll
        self.bankroll = starting_bankroll
        self.current_bet = STARTING_BET
        self.betting_on = "Banker"  # Start with Banker
        self.current_increment = PLAYER_INCREMENT
        
        # Statistics tracking
        self.hands_played = 0
        self.wins = 0
        self.losses = 0
        self.ties = 0
        self.bankroll_history = [starting_bankroll]
        self.bet_history = [STARTING_BET]
        self.side_history = ["Player"]
        self.max_bet_reached = STARTING_BET
        self.switches = 0
        
    def get_current_increment(self) -> float:
        """Get the appropriate increment based on current betting side and bet size."""
        if self.betting_on == "Player":
            return PLAYER_INCREMENT
        else:  # Banker
            return get_banker_increment(self.current_bet)
    
    def play_hand(self) -> str:
        """
        Simulate one hand of baccarat.
        Returns: 'banker', 'player', or 'tie'
        """
        rand = np.random.random()
        if rand < BANKER_WIN_PROB:
            return 'banker'
        elif rand < BANKER_WIN_PROB + PLAYER_WIN_PROB:
            return 'player'
        else:
            return 'tie'
    
    def adjust_bet_after_win(self):
        """Decrease bet after a win."""
        self.current_increment = self.get_current_increment()
        new_bet = self.current_bet - self.current_increment
        
        # Check if we need to switch sides
        if new_bet <= SWITCH_BET_THRESHOLD:
            # Switch sides
            self.betting_on = "Banker" #if self.betting_on == "Player" else "Player"
            self.current_bet = STARTING_BET
            self.switches += 1
        else:
            self.current_bet = round(new_bet, 2)
        
        # Update increment for new bet size
        self.current_increment = self.get_current_increment()
    
    def adjust_bet_after_loss(self):
        """Increase bet after a loss."""
        self.current_increment = self.get_current_increment()
        self.current_bet = round(self.current_bet + self.current_increment, 2)
        
        # Update increment for new bet size (in case it crossed a threshold)
        self.current_increment = self.get_current_increment()
    
    def play_one_hand(self) -> bool:
        """
        Play one hand and update bankroll.
        Returns False if bankrupt, True otherwise.
        """
        # Check if we can afford the bet
        if self.bankroll < self.current_bet:
            return False  # Bankrupt
        
        self.hands_played += 1
        self.outcome = self.play_hand()
        
        if self.outcome == 'tie':
            # Bet is returned, no change to bankroll
            self.ties += 1
        elif (self.outcome == 'banker' and self.betting_on == "Banker") or \
             (self.outcome == 'player' and self.betting_on == "Player"):
            # We won
            self.wins += 1
            if self.betting_on == "Banker":
                # Apply 5% commission on Banker wins
                winnings = self.current_bet * (1 - BANKER_COMMISSION)
            else:
                # No commission on Player wins
                winnings = self.current_bet
            
            self.bankroll += winnings

            self.adjust_bet_after_win()
        else:
            # We lost
            self.losses += 1
            self.bankroll -= self.current_bet
            self.adjust_bet_after_loss()
        
        # Track statistics
        self.bankroll_history.append(self.bankroll)
        self.bet_history.append(self.current_bet)
        self.side_history.append(self.betting_on)
        self.max_bet_reached = max(self.max_bet_reached, self.current_bet)
        
        return self.bankroll > 0
    
    def simulate(self, num_hands: int = 200) -> Dict:
        """
        Simulate a specified number of hands.
        Returns dictionary with simulation results.
        """
        bankroll_start = self.bankroll

        for i in range(num_hands):
            bankrupt = self.play_one_hand() 
            # print("================================")
            # print( f"bankroll  : {self.bankroll}")
            # print( f"current_bet: {self.current_bet}")
            # print( f"current_increment: {self.current_increment}")
            # print( f"outcome: {self.outcome}")
            # print( f"wins: {self.wins} , losses: {self.losses} , ties: {self.ties} ")
            
            if not bankrupt:
                # Bankrupt
                break
            elif self.bankroll > bankroll_start + 100:  # Arbitrary cap to prevent runaway profits at 100$
                break
            elif self.losses == self.wins  and self.bankroll > bankroll_start + 6:
                print(f" Losses {self.losses} =  Wins {self.wins}   {self.bankroll} ")
                break
            elif self.bankroll + 13 < bankroll_start :
                break
            # elif self.max_bet_reached > 5.00 :
            #     break

        return {
            'final_bankroll': self.bankroll,
            'profit_loss': self.bankroll - self.initial_bankroll,
            'hands_played': self.hands_played,
            'wins': self.wins,
            'losses': self.losses,
            'ties': self.ties,
            'max_bet': self.max_bet_reached,
            'switches': self.switches,
            'bankrupt': self.bankroll <= 0,
            'bankroll_history': self.bankroll_history.copy(),
            'bet_history': self.bet_history.copy(),
            'side_history': self.side_history.copy(),
            'max_drawdown': self.calculate_max_drawdown(),
        }
    
    def calculate_max_drawdown(self) -> float:
        """Calculate maximum drawdown from peak."""
        peak = self.initial_bankroll
        max_dd = 0
        
        for balance in self.bankroll_history:
            if balance > peak:
                peak = balance
            dd = peak - balance
            if dd > max_dd:
                max_dd = dd
        
        return max_dd


def run_simulations(num_simulations: int = 1000, num_hands: int = 1000) -> pd.DataFrame:
    """
    Run multiple simulations and collect results.
    """
    results = []
    
    print(f"Running {num_simulations} simulations of {num_hands} hands each...")
    
    for i in range(num_simulations):
        if (i + 1) % 100 == 0:
            print(f"  Completed {i + 1}/{num_simulations} simulations...")
        
        strategy = BaccaratStrategy(STARTING_BANKROLL)
        result = strategy.simulate(num_hands)
        results.append(result)
    
    return pd.DataFrame([{
        'final_bankroll': r['final_bankroll'],
        'profit_loss': r['profit_loss'],
        'hands_played': r['hands_played'],
        'wins': r['wins'],
        'losses': r['losses'],
        'ties': r['ties'],
        'max_bet': r['max_bet'],
        'switches': r['switches'],
        'bankrupt': r['bankrupt'],
        'max_drawdown': r['max_drawdown'],
    } for r in results]), [r['bankroll_history'] for r in results]


def create_visualizations(df: pd.DataFrame, sample_histories: List[List[float]]):
    """Create all visualizations for the analysis."""
    
    # 1. Histogram of final bankrolls
    fig1 = go.Figure()
    fig1.add_trace(go.Histogram(
        x=df['final_bankroll'],
        nbinsx=50,
        name='Final Bankroll',
        marker_color='rgba(50, 150, 250, 0.7)'
    ))
    fig1.add_vline(x=STARTING_BANKROLL, line_dash="dash", line_color="red", 
                   annotation_text="Starting Bankroll ($1000)")
    fig1.add_vline(x=df['final_bankroll'].mean(), line_dash="dash", line_color="green",
                   annotation_text=f"Mean: ${df['final_bankroll'].mean():.2f}")
    fig1.update_layout(
        title="Distribution of Final Bankrolls (1000 Simulations)",
        xaxis_title="Final Bankroll ($)",
        yaxis_title="Frequency",
        showlegend=True,
        height=500
    )
    fig1.write_html('E:\\dev\\src\\CasinoPlayer\\Stats\\bankroll_distribution.html', include_plotlyjs='cdn')
    print("✓ Created bankroll distribution histogram")
    
    # 2. Sample bankroll progression (10 random samples)
    fig2 = go.Figure()
    sample_indices = np.random.choice(len(sample_histories), min(10, len(sample_histories)), replace=False)
    
    for idx in sample_indices:
        history = sample_histories[idx]
        fig2.add_trace(go.Scatter(
            x=list(range(len(history))),
            y=history,
            mode='lines',
            name=f'Simulation {idx+1}',
            opacity=0.7,
            line=dict(width=1.5)
        ))
    
    fig2.add_hline(y=STARTING_BANKROLL, line_dash="dash", line_color="red",
                   annotation_text="Starting Bankroll")
    fig2.add_hline(y=0, line_dash="dash", line_color="black",
                   annotation_text="Bankruptcy")
    fig2.update_layout(
        title="Sample Bankroll Progressions (10 Random Simulations)",
        xaxis_title="Hand Number",
        yaxis_title="Bankroll ($)",
        showlegend=True,
        height=600
    )
    fig2.write_html('E:\\dev\\src\\CasinoPlayer\\Stats\\bankroll_progressions.html', include_plotlyjs='cdn')
    print("✓ Created sample bankroll progression chart")
    
    # 3. Box plot of outcomes
    fig3 = go.Figure()
    
    profitable = df[df['profit_loss'] > 0]
    breakeven = df[df['profit_loss'] == 0]
    loss_no_bankrupt = df[(df['profit_loss'] < 0) & (~df['bankrupt'])]
    bankrupt = df[df['bankrupt']]
    
    categories = []
    values = []
    
    if len(profitable) > 0:
        categories.extend(['Profit'] * len(profitable))
        values.extend(profitable['final_bankroll'].tolist())
    
    if len(loss_no_bankrupt) > 0:
        categories.extend(['Loss (Not Bankrupt)'] * len(loss_no_bankrupt))
        values.extend(loss_no_bankrupt['final_bankroll'].tolist())
    
    if len(bankrupt) > 0:
        categories.extend(['Bankrupt'] * len(bankrupt))
        values.extend(bankrupt['final_bankroll'].tolist())
    
    fig3.add_trace(go.Box(
        x=categories,
        y=values,
        marker_color='rgba(50, 150, 250, 0.7)',
        boxmean='sd'
    ))
    fig3.add_hline(y=STARTING_BANKROLL, line_dash="dash", line_color="red",
                   annotation_text="Starting Bankroll")
    fig3.update_layout(
        title="Final Bankroll by Outcome Type",
        xaxis_title="Outcome Category",
        yaxis_title="Final Bankroll ($)",
        height=500
    )
    fig3.write_html('E:\\dev\\src\\CasinoPlayer\\Stats\\outcome_boxplot.html', include_plotlyjs='cdn')
    print("✓ Created outcome box plot")
    
    # 4. Win/Loss/Bankruptcy probability summary (bar chart)
    prob_profit = (df['profit_loss'] > 0).sum() / len(df) * 100
    prob_loss = ((df['profit_loss'] < 0) & (~df['bankrupt'])).sum() / len(df) * 100
    prob_bankrupt = df['bankrupt'].sum() / len(df) * 100
    prob_breakeven = (df['profit_loss'] == 0).sum() / len(df) * 100
    
    fig4 = go.Figure()
    fig4.add_trace(go.Bar(
        x=['Profit', 'Loss (Not Bankrupt)', 'Bankrupt', 'Break-even'],
        y=[prob_profit, prob_loss, prob_bankrupt, prob_breakeven],
        marker_color=['green', 'orange', 'red', 'gray'],
        text=[f'{prob_profit:.1f}%', f'{prob_loss:.1f}%', 
              f'{prob_bankrupt:.1f}%', f'{prob_breakeven:.1f}%'],
        textposition='auto',
    ))
    fig4.update_layout(
        title="Probability of Different Outcomes",
        xaxis_title="Outcome",
        yaxis_title="Probability (%)",
        height=500
    )
    fig4.write_html('E:\\dev\\src\\CasinoPlayer\\Stats\\outcome_probabilities.html', include_plotlyjs='cdn')
    print("✓ Created outcome probabilities chart")
    
    # 5. Profit/Loss distribution (excluding bankruptcies)
    fig5 = go.Figure()
    non_bankrupt_pl = df[~df['bankrupt']]['profit_loss']
    
    fig5.add_trace(go.Histogram(
        x=non_bankrupt_pl,
        nbinsx=50,
        marker_color='rgba(100, 200, 100, 0.7)',
        name='Profit/Loss'
    ))
    fig5.add_vline(x=0, line_dash="dash", line_color="red",
                   annotation_text="Break-even")
    fig5.add_vline(x=non_bankrupt_pl.mean(), line_dash="dash", line_color="blue",
                   annotation_text=f"Mean: ${non_bankrupt_pl.mean():.2f}")
    fig5.update_layout(
        title="Profit/Loss Distribution (Excluding Bankruptcies)",
        xaxis_title="Profit/Loss ($)",
        yaxis_title="Frequency",
        height=500
    )
    fig5.write_html('E:\\dev\\src\\CasinoPlayer\\Stats\\profit_loss_distribution.html', include_plotlyjs='cdn')
    print("✓ Created profit/loss distribution chart")


def calculate_statistics(df: pd.DataFrame) -> Dict:
    """Calculate comprehensive statistics from simulation results."""
    
    total_sims = len(df)
    profitable_sims = (df['profit_loss'] > 0).sum()
    bankrupt_sims = df['bankrupt'].sum()
    loss_sims = ((df['profit_loss'] < 0) & (~df['bankrupt'])).sum()
    
    stats = {
        'total_simulations': total_sims,
        'profitable_count': profitable_sims,
        'loss_count': loss_sims,
        'bankrupt_count': bankrupt_sims,
        'prob_profit': profitable_sims / total_sims * 100,
        'prob_loss': loss_sims / total_sims * 100,
        'prob_bankrupt': bankrupt_sims / total_sims * 100,
        'mean_final_bankroll': df['final_bankroll'].mean(),
        'median_final_bankroll': df['final_bankroll'].median(),
        'std_final_bankroll': df['final_bankroll'].std(),
        'min_final_bankroll': df['final_bankroll'].min(),
        'max_final_bankroll': df['final_bankroll'].max(),
        'mean_profit_loss': df['profit_loss'].mean(),
        'median_profit_loss': df['profit_loss'].median(),
        'mean_max_drawdown': df['max_drawdown'].mean(),
        'median_max_drawdown': df['max_drawdown'].median(),
        'mean_max_bet': df['max_bet'].mean(),
        'max_bet_overall': df['max_bet'].max(),
        'mean_switches': df['switches'].mean(),
    }
    
    # Statistics for non-bankrupt simulations
    non_bankrupt = df[~df['bankrupt']]
    if len(non_bankrupt) > 0:
        stats['mean_profit_loss_non_bankrupt'] = non_bankrupt['profit_loss'].mean()
        stats['median_profit_loss_non_bankrupt'] = non_bankrupt['profit_loss'].median()
    
    # Statistics for profitable simulations
    profitable = df[df['profit_loss'] > 0]
    if len(profitable) > 0:
        stats['mean_profit_when_profitable'] = profitable['profit_loss'].mean()
        stats['median_profit_when_profitable'] = profitable['profit_loss'].median()
    
    # Statistics for loss simulations (non-bankrupt)
    losses = df[(df['profit_loss'] < 0) & (~df['bankrupt'])]
    if len(losses) > 0:
        stats['mean_loss_when_losing'] = losses['profit_loss'].mean()
        stats['median_loss_when_losing'] = losses['profit_loss'].median()
    
    return stats


def print_analysis(stats: Dict):
    """Print comprehensive analysis results."""
    
    print("\n" + "="*80)
    print("BACCARAT BETTING STRATEGY ANALYSIS RESULTS")
    print("="*80)
    
    print(f"\n📊 SIMULATION PARAMETERS:")
    print(f"   • Starting Bankroll: ${STARTING_BANKROLL:.2f}")
    print(f"   • Number of Simulations: {stats['total_simulations']:,}")
    print(f"   • Hands per Simulation: 1,000")
    print(f"   • Starting Bet: ${STARTING_BET:.2f}")
    
    print(f"\n🎯 OUTCOME PROBABILITIES:")
    print(f"   • Probability of Profit: {stats['prob_profit']:.2f}%")
    print(f"   • Probability of Loss: {stats['prob_loss']:.2f}%")
    print(f"   • Probability of Bankruptcy: {stats['prob_bankrupt']:.2f}%")
    
    print(f"\n💰 EXPECTED RETURNS:")
    print(f"   • Mean Final Bankroll: ${stats['mean_final_bankroll']:.2f}")
    print(f"   • Median Final Bankroll: ${stats['median_final_bankroll']:.2f}")
    print(f"   • Expected Profit/Loss: ${stats['mean_profit_loss']:.2f}")
    print(f"   • Median Profit/Loss: ${stats['median_profit_loss']:.2f}")
    
    print(f"\n📈 BANKROLL STATISTICS:")
    print(f"   • Standard Deviation: ${stats['std_final_bankroll']:.2f}")
    print(f"   • Minimum Final Bankroll: ${stats['min_final_bankroll']:.2f}")
    print(f"   • Maximum Final Bankroll: ${stats['max_final_bankroll']:.2f}")
    
    print(f"\n⚠️  RISK METRICS:")
    print(f"   • Mean Maximum Drawdown: ${stats['mean_max_drawdown']:.2f}")
    print(f"   • Median Maximum Drawdown: ${stats['median_max_drawdown']:.2f}")
    print(f"   • Mean Maximum Bet: ${stats['mean_max_bet']:.2f}")
    print(f"   • Overall Maximum Bet: ${stats['max_bet_overall']:.2f}")
    print(f"   • Mean Side Switches: {stats['mean_switches']:.1f}")
    
    if 'mean_profit_when_profitable' in stats:
        print(f"\n✅ WHEN PROFITABLE:")
        print(f"   • Count: {stats['profitable_count']:,} simulations")
        print(f"   • Mean Profit: ${stats['mean_profit_when_profitable']:.2f}")
        print(f"   • Median Profit: ${stats['median_profit_when_profitable']:.2f}")
    
    if 'mean_loss_when_losing' in stats:
        print(f"\n❌ WHEN LOSING (NOT BANKRUPT):")
        print(f"   • Count: {stats['loss_count']:,} simulations")
        print(f"   • Mean Loss: ${stats['mean_loss_when_losing']:.2f}")
        print(f"   • Median Loss: ${stats['median_loss_when_losing']:.2f}")
    
    if stats['bankrupt_count'] > 0:
        print(f"\n💀 BANKRUPTCY:")
        print(f"   • Count: {stats['bankrupt_count']:,} simulations")
        print(f"   • Average Bankroll Lost: ${STARTING_BANKROLL:.2f}")
    
    print("\n" + "="*80)


def main():
    """Main execution function."""
    
    # Set random seed for reproducibility
    import time
    current_sec = int(time.time())  # Get current time in microseconds

    np.random.seed(current_sec)
    
    # Run simulations
    print("Starting Baccarat Strategy Simulation...")
    print(f"Starting Bankroll: ${STARTING_BANKROLL:.2f}")
    print(f"Starting Bet: ${STARTING_BET:.2f}")
    print(f"Player Increment: ${PLAYER_INCREMENT:.2f}")
    print(f"Banker Increment: Dynamic (based on bet size)")
    print()
    
    df, sample_histories = run_simulations(num_simulations=2000, num_hands=50)
    
    print("\n✓ Simulations complete!")
    print("\nCalculating statistics...")
    
    # Calculate statistics
    stats = calculate_statistics(df)
    
    # Print analysis
    print_analysis(stats)
    
    # Create visualizations
    print("\nCreating visualizations...")
    create_visualizations(df, sample_histories)
    
    # Save results to CSV
    df.to_csv('E:\\dev\\src\\CasinoPlayer\\Stats\\simulation_results.csv', index=False)
    print("\n✓ Results saved to simulation_results.csv")
    
    # Save statistics to JSON
    # with open('E:\\dev\\src\\CasinoPlayer\\Stats\\statistics.json', 'w') as f:
    #     json.dump(stats, f, indent=2)
    # print("✓ Statistics saved to statistics.json")
    
    # Calculate mathematical expectation
    print("\n" + "="*80)
    print("MATHEMATICAL ANALYSIS")
    print("="*80)
    
    # House edge calculation
    banker_ev = BANKER_WIN_PROB * 0.95 - PLAYER_WIN_PROB  # 0.95 due to commission
    player_ev = PLAYER_WIN_PROB - BANKER_WIN_PROB
    
    print(f"\nTheoretical House Edge:")
    print(f"   • Banker bet EV: {banker_ev:.4f} ({banker_ev*100:.3f}%)")
    print(f"   • Player bet EV: {player_ev:.4f} ({player_ev*100:.3f}%)")
    print(f"   • Banker house edge: {-banker_ev*100:.3f}%")
    print(f"   • Player house edge: {-player_ev*100:.3f}%")
    
    print(f"\n📌 CONCLUSION:")
    print(f"   The expected value per bet is NEGATIVE due to the house edge.")
    print(f"   Expected loss per $1 wagered: ~${abs(player_ev):.4f}")
    print(f"   Over 1000 hands with varying bet sizes, the house edge compounds.")
    print(f"   Mean expected profit/loss from simulations: ${stats['mean_profit_loss']:.2f}")
    
    if stats['mean_profit_loss'] < 0:
        print(f"\n   ⚠️  This strategy LOSES money on average!")
    else:
        print(f"\n   ✓ This strategy appears profitable on average.")
    
    print("\n" + "="*80)
    
    print("\n🎨 Visualizations created:")
    print("   • bankroll_distribution.html")
    print("   • bankroll_progressions.html")
    print("   • outcome_boxplot.html")
    print("   • outcome_probabilities.html")
    print("   • profit_loss_distribution.html")
    
    print("\n✅ Analysis complete!")


if __name__ == "__main__":
    main()
