
async function updateRatingsTable(division, sport, league, season){
    const leagueParam = league ? `&league=${encodeURIComponent(league)}` : ""
    const seasonParam = season ? `&season=${encodeURIComponent(season)}` : ""
    const querySuffix = `${leagueParam}${seasonParam}`

    const response = await fetch(`/${sport}/divisions?division=${encodeURIComponent(division)}${querySuffix}`)
    const data = await response.json()
    const table = document.getElementById('table-body')

    const currentlySelected = document.querySelector(`.selected-division-${sport}`)
    if (currentlySelected) {
        currentlySelected.classList.remove(`selected-division-${sport}`)
    }

    const newlySelected = document.getElementById(division)
    if (newlySelected) {
        newlySelected.classList.add(`selected-division-${sport}`)
    }

    table.innerHTML = ''

    Object.values(data).forEach((element,index) => {
        const tr = document.createElement('tr')
        tr.setAttribute("id", `${element[0]}`)
        tr.classList.add('click-pointer')
        tr.onclick = function(){

            window.location.href = `/${sport}/team?team=${encodeURIComponent(element[0])}${querySuffix}`;
        } 
        tr.innerHTML = `
            <td>${index+1}</td>
            <td>${element[0]}</td>
            <td style="text-align: center;">${element[1]['elo']}</td>
            <td style="text-align: center;">${element[1]['games'].length}</td>
            <td style="text-align: center;">${getPCT(element[1]['record'], sport)}</td>
        `   
        table.appendChild(tr)
    });
}



async function updateRatingsTablePageRank(division, sport, league){
    const leagueParam = league ? `&league=${encodeURIComponent(league)}` : ""

    const response = await fetch(`/${sport}/divisions?division=${encodeURIComponent(division)}${leagueParam}`)
    const data = await response.json()
    const table = document.getElementById('table-body')

    const currentlySelected = document.getElementsByClassName(`selected-division-${sport}`)
    if (currentlySelected.length > 0) {
        currentlySelected[0].classList.remove(`selected-division-${sport}`)
    }

    const newlySelected = document.getElementById(division)
    if (newlySelected) {
        newlySelected.classList.add(`selected-division-${sport}`)
    }

    table.innerHTML = ''
    const sortedData = Object.entries(data).sort((a, b) => {
            return b[1][1]['index_score'] - a[1][1]['index_score'];
    });
    console.log(sortedData)
    sortedData.forEach((element,index) => {
        const tr = document.createElement('tr')
        tr.setAttribute("id", `${element[0]}`)
        tr.classList.add('click-pointer')
        tr.onclick = function(){
            window.location.href= `/${sport}/team?team=${encodeURIComponent(element[1][0])}${leagueParam}`;
        } 
        tr.innerHTML = `
            <td>${index+1}</td>
            <td>${element[1][0]}</td>
            <td style="text-align:center;">${element[1][1]['index_score'].toFixed(2)}</td>
            <td style="text-align:center;">${element[1][1]['games'].length}</td>
            <td style="text-align:center;">${getPCT(element[1][1]['record'], sport)}</td>
        `   
        table.appendChild(tr)
    });
}


async function updateRatingsTablePR(timeframe, sport, league){
    const leagueQuery = league ? `?league=${encodeURIComponent(league)}` : ""
    const teamLeagueParam = league ? `&league=${encodeURIComponent(league)}` : ""

    const response = await fetch(`/${sport}/powerrankingsdata${leagueQuery}`)
    const data = await response.json()
    const table = document.getElementById('table-body')

    table.innerHTML = ''
    const currentlySelected = document.querySelector(`.selected-division-${sport}`)
    if (currentlySelected) {
        currentlySelected.classList.remove(`selected-division-${sport}`)
    }

    const newlySelected = document.getElementById(timeframe)
    if (newlySelected) {
        newlySelected.classList.add(`selected-division-${sport}`)
    }

    Object.values(data[timeframe]).forEach((element,index) => {
        const tr = document.createElement('tr')
        tr.setAttribute("id", `${element[0]}`)
        tr.classList.add('click-pointer')
        tr.onclick = function(){

            window.location.href= `/${sport}/team?team=${encodeURIComponent(element[0])}${teamLeagueParam}`;
        } 
        tr.innerHTML = `
            <td>${index+1}</td>
            <td>${element[0]}</td>
            <td>${element[1]['rating']}</td>
        `   
        
        table.appendChild(tr)
    });

    
}

function getPCT(record,sport){
    if (sport == "hockey" || sport == "NHLhockey"){
        const fields = record.split('-')
        const wins = parseFloat(fields[0]) + parseFloat(fields[2])
        const losses = parseFloat(fields[1])
        const total = wins + losses

        return total > 0 ? (wins / total).toFixed(2) : "0.00"
    } else{
        const fields = record.split('-')
        const wins = parseFloat(fields[0])
        const losses = parseFloat(fields[1])
        const total = wins + losses

        return total > 0 ? (wins / total).toFixed(2) : "0.00"

    }
}

async function displayTeamData(teamname, sport, division = "all"){
    const response = await fetch(`/${sport}/divisions?division=${encodeURIComponent(division)}`)
    const data = await response.json()

}